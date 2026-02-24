#!/usr/bin/env python3
"""Run non-critical quality checks with merge-mode aware behavior."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def load_merge_mode(root: Path) -> str:
    cfg_path = root / "scaffold.config.json"
    if not cfg_path.exists():
        return "strict"
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return "strict"
    mode = cfg.get("mergeMode", "strict")
    return mode if mode in {"strict", "throughput"} else "strict"


def run_check(root: Path, command: list[str]) -> tuple[bool, str]:
    result = subprocess.run(command, cwd=str(root), capture_output=True, text=True, check=False)
    output = (result.stdout + "\n" + result.stderr).strip()
    return result.returncode == 0, output


def write_report(destination: str, report: dict) -> None:
    if not destination:
        return

    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if destination == "stdout":
        print(payload)
        return

    out = Path(destination).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(payload + "\n", encoding="utf-8")


def write_followup(root: Path, failures: list[dict]) -> Path:
    followup_dir = root / ".codex" / "followups"
    followup_dir.mkdir(parents=True, exist_ok=True)
    followup_path = followup_dir / "noncritical-checks.md"

    lines = [
        "# Non-Critical Check Follow-ups",
        "",
        "Merge mode is `throughput`; non-critical failures are recorded for follow-up.",
        "",
    ]
    for failure in failures:
        lines.append(f"- **{failure['name']}**")
        lines.append(f"  - Command: `{failure['command']}`")
        lines.append(f"  - Output: `{failure['output'][:300] or 'no output'}`")
    lines.append("")

    followup_path.write_text("\n".join(lines), encoding="utf-8")
    return followup_path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="", help="Either 'stdout' or an absolute report path")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    merge_mode = load_merge_mode(root)

    checks: list[tuple[str, list[str]]] = []
    if (root / "scripts" / "doc_gardening.py").exists():
        checks.append(("doc-gardening", [sys.executable, "scripts/doc_gardening.py", "--check", "--report", "stdout"]))
    if (root / "scripts" / "quality_grade_refresh.py").exists():
        checks.append(
            (
                "quality-grade-refresh",
                [sys.executable, "scripts/quality_grade_refresh.py", "--check", "--max-age-days", "7", "--report", "stdout"],
            )
        )
    if (root / "scripts" / "check_taste_invariants.py").exists():
        checks.append(("taste-invariants-soft", [sys.executable, "scripts/check_taste_invariants.py", "--severity", "soft"]))
    if (root / "scripts" / "budget_check.py").exists():
        budget_command = [
            sys.executable,
            "scripts/budget_check.py",
            "--mode",
            merge_mode,
            "--report",
            ".codex/reports/budgets.json",
        ]
        task_hint = os.environ.get("CODEX_TASK", "").strip()
        if task_hint:
            budget_command.extend(["--task", task_hint])
        checks.append(("performance-budgets", budget_command))

    if not checks:
        print("[OK] no non-critical checks available in this profile")
        return 0

    checks_report: list[dict] = []
    failures: list[dict] = []
    for name, command in checks:
        passed, output = run_check(root, command)
        check_result = {
            "name": name,
            "command": " ".join(command),
            "passed": passed,
            "output": output[:1200],
        }
        checks_report.append(check_result)

        if passed:
            print(f"[OK] {name} passed")
            continue
        failures.append(check_result)

    if not failures:
        report = {
            "tool": "run_non_critical_checks",
            "mergeMode": merge_mode,
            "summary": {
                "totalChecks": len(checks),
                "failedChecks": 0,
                "followupWritten": False,
            },
            "checks": checks_report,
            "failures": [],
            "followupPath": None,
        }
        write_report(args.report, report)
        print("[OK] all non-critical checks passed")
        return 0

    if merge_mode == "throughput":
        followup = write_followup(root, failures)
        report = {
            "tool": "run_non_critical_checks",
            "mergeMode": merge_mode,
            "summary": {
                "totalChecks": len(checks),
                "failedChecks": len(failures),
                "followupWritten": True,
            },
            "checks": checks_report,
            "failures": failures,
            "followupPath": str(followup.relative_to(root)),
        }
        write_report(args.report, report)
        print(f"[WARN] non-critical checks failed in throughput mode; follow-up recorded at {followup}")
        return 0

    report = {
        "tool": "run_non_critical_checks",
        "mergeMode": merge_mode,
        "summary": {
            "totalChecks": len(checks),
            "failedChecks": len(failures),
            "followupWritten": False,
        },
        "checks": checks_report,
        "failures": failures,
        "followupPath": None,
    }
    write_report(args.report, report)

    print("[ERROR] non-critical checks failed in strict mode:")
    for failure in failures:
        print(f"- {failure['name']}")
        if failure["output"]:
            print(f"  {failure['output']}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
