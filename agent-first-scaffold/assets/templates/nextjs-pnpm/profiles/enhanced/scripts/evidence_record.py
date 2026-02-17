#!/usr/bin/env python3
"""Generate before/after evidence package for a task."""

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


def main() -> int:
    parser = argparse.ArgumentParser(description="Record failure/success evidence")
    parser.add_argument("--issue", required=True)
    parser.add_argument("--scenario", default="ui_scenarios/smoke.json")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    evidence_root = root / ".codex" / "artifacts" / "evidence" / args.issue
    evidence_root.mkdir(parents=True, exist_ok=True)

    failure_dir = evidence_root / "failure"
    success_dir = evidence_root / "success"

    results: dict[str, dict[str, object]] = {}

    if args.dry_run:
        failure_dir.mkdir(parents=True, exist_ok=True)
        success_dir.mkdir(parents=True, exist_ok=True)
        (failure_dir / "report.json").write_text('{"dry_run": true, "stage": "failure"}\n', encoding="utf-8")
        (success_dir / "report.json").write_text('{"dry_run": true, "stage": "success"}\n', encoding="utf-8")
        results["failure"] = {"ok": True, "dry_run": True}
        results["success"] = {"ok": True, "dry_run": True}
    else:
        rc_f, out_f = run(
            ["node", "scripts/ui_run_playwright.mjs", "--scenario", args.scenario, "--task", f"{args.issue}-failure", "--out-dir", str(failure_dir.relative_to(root))],
            root,
        )
        rc_s, out_s = run(
            ["node", "scripts/ui_run_playwright.mjs", "--scenario", args.scenario, "--task", f"{args.issue}-success", "--out-dir", str(success_dir.relative_to(root))],
            root,
        )
        results["failure"] = {"ok": rc_f == 0, "output": out_f[:1000]}
        results["success"] = {"ok": rc_s == 0, "output": out_s[:1000]}

    summary = [
        f"# Evidence Report: {args.issue}",
        "",
        "## Artifacts",
        f"- Failure: `{failure_dir.relative_to(root)}`",
        f"- Success: `{success_dir.relative_to(root)}`",
        "",
        "## Results",
        f"- Failure stage ok: `{results['failure']['ok']}`",
        f"- Success stage ok: `{results['success']['ok']}`",
        "",
    ]
    report_md = evidence_root / "before_after.md"
    report_md.write_text("\n".join(summary), encoding="utf-8")

    report_json = evidence_root / "report.json"
    report_json.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({"issue": args.issue, "report": str(report_md.relative_to(root))}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
