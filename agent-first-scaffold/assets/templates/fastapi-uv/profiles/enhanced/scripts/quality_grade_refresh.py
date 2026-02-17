#!/usr/bin/env python3
"""Refresh and validate quality gradecard timestamps with bounded staleness."""

from __future__ import annotations

import argparse
import json
import re
from datetime import date, datetime, timedelta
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
    parser.add_argument("--max-age-days", type=int, default=7)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    gradecard = root / "docs" / "quality" / "gradecard.md"

    if not gradecard.exists():
        report = {
            "tool": "quality_grade_refresh",
            "root": str(root),
            "summary": {"total_findings": 1, "updated": False},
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
    cutoff = date.today() - timedelta(days=args.max_age_days)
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

        stale = False
        invalid_date = False

        try:
            last_date = datetime.strptime(last_updated, "%Y-%m-%d").date()
            if last_date < cutoff:
                stale = True
        except ValueError:
            invalid_date = True

        if stale or invalid_date:
            findings.append(
                {
                    "type": "stale_grade_row" if stale else "invalid_grade_row_date",
                    "file": "docs/quality/gradecard.md",
                    "severity": "medium",
                    "message": (
                        f"{domain}/{layer} has stale Last Updated: {last_updated} "
                        f"(max age {args.max_age_days} days)"
                        if stale
                        else f"{domain}/{layer} has invalid Last Updated: {last_updated}"
                    ),
                    "remediation": "Refresh row timestamp to current date",
                }
            )
            if args.write:
                line = f"| {domain} | {layer} | {grade} | {today} | {notes} |"

        updated_lines.append(line)

    updated = bool(args.write and updated_lines != lines)
    if updated:
        gradecard.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")

    report = {
        "tool": "quality_grade_refresh",
        "root": str(root),
        "summary": {
            "total_findings": len(findings),
            "updated": updated,
            "max_age_days": args.max_age_days,
        },
        "findings": findings,
    }

    write_report(args.report, report)

    if args.check and findings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
