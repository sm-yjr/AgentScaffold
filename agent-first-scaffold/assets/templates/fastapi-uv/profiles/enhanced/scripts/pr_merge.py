#!/usr/bin/env python3
"""Merge PR only when mechanical safety gates are satisfied."""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path


DEFAULT_ALLOWLIST = "docs/**,docs/*"


def load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_path(root: Path, raw: str) -> Path:
    candidate = Path(raw).expanduser()
    if candidate.is_absolute():
        return candidate.resolve()
    return (root / candidate).resolve()


def write_report(destination: str, payload: dict[str, object]) -> None:
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    if destination == "stdout":
        print(text)
        return
    out = Path(destination).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Safely merge PR when gates pass")
    parser.add_argument("--pr", default="", help="PR number or URL; default is current branch PR")
    parser.add_argument("--review-actions", default=".codex/followups/review_actions.json")
    parser.add_argument("--allow", default=DEFAULT_ALLOWLIST)
    parser.add_argument("--allowlist-report", default=".codex/reports/automerge-allowlist.json")
    parser.add_argument("--paths", default="", help="Optional comma-separated path override for allowlist checks")
    parser.add_argument("--evidence-report", default="")
    parser.add_argument("--require-evidence", action="store_true")
    parser.add_argument("--execute", action="store_true", help="Execute merge command when gates pass")
    parser.add_argument("--merge-args", default="--squash --auto")
    parser.add_argument("--report", default="stdout")
    return parser.parse_args()


def evaluate_review_actions(actions: dict[str, object]) -> list[str]:
    blockers: list[str] = []
    if actions.get("status") != "ok":
        blockers.append("review actions status is not ok")
    if actions.get("blocking_items"):
        blockers.append("review has CHANGES_REQUESTED items")
    if actions.get("failing_checks"):
        blockers.append("PR has failing checks")
    if actions.get("open_questions"):
        blockers.append("PR has unresolved reviewer questions")
    return blockers


def run_allowlist(root: Path, allow: str, report_path: Path, paths: str) -> tuple[bool, str]:
    command = [
        sys.executable,
        "scripts/check_automerge_allowlist.py",
        "--allow",
        allow,
        "--report",
        str(report_path),
    ]
    if paths.strip():
        command.extend(["--paths", paths.strip()])
    result = subprocess.run(command, cwd=str(root), capture_output=True, text=True, check=False)
    if result.returncode == 0:
        return True, ""
    details = (result.stdout + "\n" + result.stderr).strip()
    return False, details or "allowlist check failed"


def check_evidence(root: Path, evidence_raw: str, required: bool) -> tuple[bool, str]:
    if not required and not evidence_raw:
        return True, ""
    evidence_path = resolve_path(root, evidence_raw or ".codex/artifacts/evidence/latest/report.json")
    if not evidence_path.exists():
        if required:
            return False, f"required evidence report missing: {evidence_path}"
        return True, ""

    try:
        payload = load_json(evidence_path)
    except Exception as exc:
        return False, f"failed to parse evidence report: {exc}"

    if payload.get("overall_ok") is True:
        return True, ""
    return False, f"evidence overall_ok is not true in {evidence_path}"


def gh_exists() -> bool:
    return subprocess.run(["gh", "--version"], capture_output=True, text=True, check=False).returncode == 0


def build_merge_command(pr: str, merge_args: str) -> list[str]:
    command = ["gh", "pr", "merge"]
    if pr:
        command.append(pr)
    command.extend(shlex.split(merge_args))
    return command


def main() -> int:
    args = parse_args()
    root = Path(__file__).resolve().parents[1]

    review_actions_path = resolve_path(root, args.review_actions)
    allowlist_report_path = resolve_path(root, args.allowlist_report)

    blockers: list[str] = []
    remediation: list[str] = []
    review_actions: dict[str, object] | None = None

    if not review_actions_path.exists():
        blockers.append(f"missing review actions file: {review_actions_path}")
        remediation.append(
            "Run python3 scripts/pr_sync_followups.py --review-actions-output .codex/followups/review_actions.json"
        )
    else:
        try:
            review_actions = load_json(review_actions_path)
            blockers.extend(evaluate_review_actions(review_actions))
        except Exception as exc:
            blockers.append(f"failed to parse review actions: {exc}")

    allowlist_ok, allowlist_error = run_allowlist(root, args.allow, allowlist_report_path, args.paths)
    if not allowlist_ok:
        blockers.append("automerge allowlist gate failed")
        if allowlist_error:
            remediation.append(allowlist_error)

    evidence_ok, evidence_error = check_evidence(root, args.evidence_report, args.require_evidence)
    if not evidence_ok:
        blockers.append("evidence gate failed")
        remediation.append(evidence_error)

    merge_command = build_merge_command(args.pr, args.merge_args)
    merge_ready = len(blockers) == 0

    if not merge_ready:
        if not remediation:
            remediation.append("Resolve blockers and rerun pr_merge.py.")
        report = {
            "tool": "pr_merge",
            "merge_ready": False,
            "executed": False,
            "pr": args.pr or None,
            "review_actions_path": str(review_actions_path),
            "allowlist_report_path": str(allowlist_report_path),
            "blockers": blockers,
            "remediation": remediation,
            "merge_command": " ".join(merge_command),
        }
        write_report(args.report, report)
        return 1

    if not args.execute:
        report = {
            "tool": "pr_merge",
            "merge_ready": True,
            "executed": False,
            "pr": args.pr or None,
            "review_actions_path": str(review_actions_path),
            "allowlist_report_path": str(allowlist_report_path),
            "blockers": [],
            "remediation": [
                "Run with --execute to perform merge.",
            ],
            "merge_command": " ".join(merge_command),
        }
        write_report(args.report, report)
        return 0

    if not gh_exists():
        report = {
            "tool": "pr_merge",
            "merge_ready": True,
            "executed": False,
            "pr": args.pr or None,
            "review_actions_path": str(review_actions_path),
            "allowlist_report_path": str(allowlist_report_path),
            "blockers": ["gh CLI not found"],
            "remediation": [
                f"Install gh and run: {' '.join(merge_command)}",
            ],
            "merge_command": " ".join(merge_command),
        }
        write_report(args.report, report)
        return 1

    result = subprocess.run(merge_command, cwd=str(root), capture_output=True, text=True, check=False)
    if result.returncode != 0:
        report = {
            "tool": "pr_merge",
            "merge_ready": True,
            "executed": False,
            "pr": args.pr or None,
            "review_actions_path": str(review_actions_path),
            "allowlist_report_path": str(allowlist_report_path),
            "blockers": ["gh pr merge failed"],
            "remediation": [(result.stdout + "\n" + result.stderr).strip()[:4000] or "no output"],
            "merge_command": " ".join(merge_command),
        }
        write_report(args.report, report)
        return 1

    report = {
        "tool": "pr_merge",
        "merge_ready": True,
        "executed": True,
        "pr": args.pr or None,
        "review_actions_path": str(review_actions_path),
        "allowlist_report_path": str(allowlist_report_path),
        "blockers": [],
        "remediation": [],
        "merge_command": " ".join(merge_command),
        "stdout": result.stdout.strip()[:4000],
    }
    write_report(args.report, report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
