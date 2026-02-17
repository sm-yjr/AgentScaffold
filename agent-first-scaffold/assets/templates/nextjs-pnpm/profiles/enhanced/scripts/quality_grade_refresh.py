#!/usr/bin/env python3
"""Refresh and validate quality gradecard timestamps."""

from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path

ROW_PATTERN = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$")


def write_report(destination: str, report: dict) -> None:
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if destination == "stdout":
        print(payload)
        return

    out = Path(destination).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(payload + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--report", default="stdout")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    gradecard = root / "docs" / "quality" / "gradecard.md"

    if not gradecard.exists():
        report = {
            "tool": "quality_grade_refresh",
            "root": str(root),
            "summary": {"total_findings": 1},
            "findings": [
                {
                    "type": "missing_gradecard",
                    "file": "docs/quality/gradecard.md",
                    "severity": "high",
                    "message": "gradecard file not found",
                    "remediation": "Create docs/quality/gradecard.md",
                }
            ],
        }
        write_report(args.report, report)
        return 1

    today = date.today().isoformat()
    lines = gradecard.read_text(encoding="utf-8").splitlines()

    findings: list[dict[str, str]] = []
    updated_lines: list[str] = []

    for line in lines:
        match = ROW_PATTERN.match(line)
        if not match:
            updated_lines.append(line)
            continue

        domain, layer, grade, last_updated, notes = [part.strip() for part in match.groups()]

        if domain.lower() == "domain" or set(domain) == {"-"}:
            updated_lines.append(line)
            continue

        if last_updated != today:
            findings.append(
                {
                    "type": "stale_grade_row",
                    "file": "docs/quality/gradecard.md",
                    "severity": "medium",
                    "message": f"{domain}/{layer} has stale Last Updated: {last_updated}",
                    "remediation": "Refresh row timestamp to current date",
                }
            )
            if args.write:
                line = f"| {domain} | {layer} | {grade} | {today} | {notes} |"

        updated_lines.append(line)

    if args.write and updated_lines != lines:
        gradecard.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")

    report = {
        "tool": "quality_grade_refresh",
        "root": str(root),
        "summary": {
            "total_findings": len(findings),
            "updated": bool(args.write and updated_lines != lines),
        },
        "findings": findings,
    }

    write_report(args.report, report)

    if args.check and findings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
