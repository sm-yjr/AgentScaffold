#!/usr/bin/env python3
"""Generate before/after evidence package from two git refs."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def run(command: list[str], cwd: Path) -> tuple[int, str]:
    result = subprocess.run(command, cwd=str(cwd), capture_output=True, text=True, check=False)
    output = (result.stdout + "\n" + result.stderr).strip()
    return result.returncode, output


def load_json(path: Path) -> dict[str, object]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def stage_outcome(stage_report: dict[str, object], ui_rc: int) -> str:
    if ui_rc != 0:
        return "fail"
    if stage_report.get("skipped"):
        return "skipped"
    return "pass"


def stage_expected_ok(expected: str, outcome: str) -> bool:
    if outcome == "skipped":
        return False
    if expected == "pass":
        return outcome == "pass"
    return outcome == "fail"


def run_stage(
    *,
    root: Path,
    issue: str,
    stage: str,
    ref: str,
    scenario: str,
    start_cmd: str,
    ready_timeout: int,
) -> dict[str, object]:
    stage_dir = root / ".codex" / "artifacts" / "evidence" / issue / stage
    stage_dir.mkdir(parents=True, exist_ok=True)
    task = f"{issue}-{stage}"

    up_cmd = [
        sys.executable,
        "scripts/worktree_up.py",
        "--task",
        task,
        "--base",
        ref,
        "--start-cmd",
        start_cmd,
        "--ready-timeout",
        str(ready_timeout),
    ]
    down_cmd = [sys.executable, "scripts/worktree_down.py", "--task", task, "--remove-worktree"]

    stage_payload: dict[str, object] = {
        "stage": stage,
        "task": task,
        "ref": ref,
        "commands": {
            "worktree_up": " ".join(up_cmd),
            "worktree_down": " ".join(down_cmd),
        },
        "worktree": {},
        "ui": {},
    }

    up_rc, up_output = run(up_cmd, root)
    stage_payload["worktree"] = {
        "up_rc": up_rc,
        "up_output": up_output[:2000],
    }
    if up_rc != 0:
        run(down_cmd, root)
        stage_payload["ui"] = {
            "rc": 1,
            "outcome": "error",
            "report_path": None,
            "report": {},
        }
        return stage_payload

    worktree_state = load_json(root / ".worktrees" / task / "state.json")
    base_url = f"http://127.0.0.1:{worktree_state.get('port', 3000)}"
    ui_cmd = [
        "node",
        "scripts/ui_run_playwright.mjs",
        "--scenario",
        scenario,
        "--task",
        task,
        "--base-url",
        base_url,
        "--out-dir",
        str(stage_dir.relative_to(root)),
    ]
    stage_payload["commands"]["ui_run_playwright"] = " ".join(ui_cmd)
    stage_payload["worktree"]["state"] = worktree_state

    ui_rc, ui_output = run(ui_cmd, root)
    report_path = stage_dir / "report.json"
    report = load_json(report_path)
    outcome = stage_outcome(report, ui_rc)

    stage_payload["ui"] = {
        "rc": ui_rc,
        "output": ui_output[:4000],
        "outcome": outcome,
        "report_path": report_path.relative_to(root).as_posix() if report_path.exists() else None,
        "report": report,
    }

    down_rc, down_output = run(down_cmd, root)
    stage_payload["worktree"]["down_rc"] = down_rc
    stage_payload["worktree"]["down_output"] = down_output[:1200]
    return stage_payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Record before/after evidence across two refs")
    parser.add_argument("--issue", required=True)
    parser.add_argument("--scenario", default="ui_scenarios/smoke.json")
    parser.add_argument("--before-ref", default="origin/main")
    parser.add_argument("--after-ref", default="HEAD")
    parser.add_argument("--before-expected", choices=["pass", "fail"], default="fail")
    parser.add_argument("--after-expected", choices=["pass", "fail"], default="pass")
    parser.add_argument("--start-cmd", default="uv run uvicorn app.main:app --port {port} --reload")
    parser.add_argument("--ready-timeout", type=int, default=90)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    evidence_root = root / ".codex" / "artifacts" / "evidence" / args.issue
    evidence_root.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        before_dir = evidence_root / "before"
        after_dir = evidence_root / "after"
        before_dir.mkdir(parents=True, exist_ok=True)
        after_dir.mkdir(parents=True, exist_ok=True)
        (before_dir / "report.json").write_text(
            json.dumps({"dry_run": True, "stage": "before"}, indent=2) + "\n",
            encoding="utf-8",
        )
        (after_dir / "report.json").write_text(
            json.dumps({"dry_run": True, "stage": "after"}, indent=2) + "\n",
            encoding="utf-8",
        )
        payload = {
            "issue": args.issue,
            "dry_run": True,
            "before": {"expected": args.before_expected, "outcome": "dry_run", "expected_ok": True},
            "after": {"expected": args.after_expected, "outcome": "dry_run", "expected_ok": True},
            "overall_ok": True,
        }
    else:
        before = run_stage(
            root=root,
            issue=args.issue,
            stage="before",
            ref=args.before_ref,
            scenario=args.scenario,
            start_cmd=args.start_cmd,
            ready_timeout=args.ready_timeout,
        )
        after = run_stage(
            root=root,
            issue=args.issue,
            stage="after",
            ref=args.after_ref,
            scenario=args.scenario,
            start_cmd=args.start_cmd,
            ready_timeout=args.ready_timeout,
        )

        before_outcome = str(before["ui"].get("outcome", "error"))
        after_outcome = str(after["ui"].get("outcome", "error"))
        before_ok = stage_expected_ok(args.before_expected, before_outcome)
        after_ok = stage_expected_ok(args.after_expected, after_outcome)

        payload = {
            "issue": args.issue,
            "dry_run": False,
            "scenario": args.scenario,
            "before": {
                "ref": args.before_ref,
                "expected": args.before_expected,
                "outcome": before_outcome,
                "expected_ok": before_ok,
                "details": before,
            },
            "after": {
                "ref": args.after_ref,
                "expected": args.after_expected,
                "outcome": after_outcome,
                "expected_ok": after_ok,
                "details": after,
            },
            "overall_ok": before_ok and after_ok,
        }

    report_json = evidence_root / "report.json"
    report_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    summary_lines = [
        f"# Evidence Report: {args.issue}",
        "",
        "## Stage Contracts",
        f"- before ref: `{args.before_ref}` (expected `{args.before_expected}`)",
        f"- after ref: `{args.after_ref}` (expected `{args.after_expected}`)",
        "",
        "## Artifact Paths",
        f"- before: `.codex/artifacts/evidence/{args.issue}/before/`",
        f"- after: `.codex/artifacts/evidence/{args.issue}/after/`",
        f"- report: `.codex/artifacts/evidence/{args.issue}/report.json`",
        "",
        "## Result Summary",
        f"- before outcome: `{payload['before']['outcome']}`",
        f"- after outcome: `{payload['after']['outcome']}`",
        f"- overall_ok: `{payload['overall_ok']}`",
        "",
    ]
    report_md = evidence_root / "before_after.md"
    report_md.write_text("\n".join(summary_lines), encoding="utf-8")

    print(
        json.dumps(
            {
                "issue": args.issue,
                "report": report_md.relative_to(root).as_posix(),
                "overall_ok": payload["overall_ok"],
            },
            indent=2,
        )
    )
    return 0 if payload["overall_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
