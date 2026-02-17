#!/usr/bin/env python3
"""Validate taste invariants for agent-generated code."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


DOC_LINK = "docs/architecture/golden-principles.md"
REQUIRED_TOKENS = [
    "shared utility",
    "typed sdk",
    "providers",
    "structured logs",
]
MAX_SOURCE_LINES = 350
SCAN_SUFFIXES = {".ts", ".tsx", ".js", ".jsx"}
SKIP_DIRS = {"node_modules", ".next", "dist", "coverage", "docs", "tests", ".git", ".codex"}
NEXT_ROUTE_METHOD_TOKENS = [
    "export async function GET",
    "export async function POST",
    "export async function PUT",
    "export async function PATCH",
    "export async function DELETE",
]
BOUNDARY_PARSE_TOKENS = ["safeParse(", ".parse(", "z.object(", "zod"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate taste invariants")
    parser.add_argument("--severity", choices=["hard", "soft", "all"], default="all")
    return parser.parse_args()


def emit(rule: str, severity: str, violation: str, remediation: str) -> dict[str, str]:
    return {
        "rule": rule,
        "severity": severity,
        "violation": violation,
        "remediation": remediation,
    }


def should_scan(path: Path) -> bool:
    if path.suffix not in SCAN_SUFFIXES:
        return False
    return not any(part in SKIP_DIRS for part in path.parts)


def validate_source_file(path: Path, root: Path, issues: list[dict[str, str]]) -> None:
    rel = path.relative_to(root).as_posix()
    content = path.read_text(encoding="utf-8", errors="ignore")
    lines = content.splitlines()

    if len(lines) > MAX_SOURCE_LINES:
        issues.append(
            emit(
                "taste.file_size",
                "soft",
                f"{rel} has {len(lines)} lines (limit {MAX_SOURCE_LINES})",
                "Split the file into smaller modules so change intent remains legible.",
            )
        )

    if ": any" in content or "as any" in content:
        issues.append(
            emit(
                "taste.no_any",
                "hard",
                f"{rel} uses 'any'",
                "Replace 'any' with concrete type or schema-validated boundary type.",
            )
        )

    if "yolo" in content.lower():
        issues.append(
            emit(
                "taste.no_yolo",
                "soft",
                f"{rel} contains YOLO-style marker",
                "Use typed SDKs and explicit boundary validation.",
            )
        )

    if "console.log(" in content:
        issues.append(
            emit(
                "taste.structured_logs",
                "hard",
                f"{rel} uses console.log",
                "Use a structured logger utility instead of ad-hoc console logging.",
            )
        )

    if rel.startswith("app/") and rel.endswith("route.ts"):
        has_handler = any(token in content for token in NEXT_ROUTE_METHOD_TOKENS)
        has_parse = any(token in content for token in BOUNDARY_PARSE_TOKENS)
        if has_handler and not has_parse:
            issues.append(
                emit(
                    "taste.boundary_parse",
                    "hard",
                    f"{rel} handles request boundaries without explicit schema parse",
                    "Parse boundary input with zod before using untrusted request payloads.",
                )
            )


def filter_issues(issues: list[dict[str, str]], severity: str) -> list[dict[str, str]]:
    if severity == "all":
        return issues
    return [issue for issue in issues if issue["severity"] == severity]


def main() -> int:
    args = parse_args()
    root = Path(__file__).resolve().parents[1]
    principles = root / DOC_LINK
    issues: list[dict[str, str]] = []

    if not principles.exists():
        issues.append(
            emit(
                "taste.doc.exists",
                "hard",
                f"Missing {DOC_LINK}",
                "Restore golden principles document in docs/architecture.",
            )
        )
    else:
        text = principles.read_text(encoding="utf-8").lower()
        for token in REQUIRED_TOKENS:
            if token not in text:
                issues.append(
                    emit(
                        "taste.doc.token",
                        "soft",
                        f"Golden principles missing token '{token}'",
                        "Add the missing token to keep invariants explicit.",
                    )
                )

    for path in root.rglob("*"):
        if not path.is_file() or not should_scan(path):
            continue
        validate_source_file(path, root, issues)

    scoped_issues = filter_issues(issues, args.severity)
    if scoped_issues:
        for issue in scoped_issues:
            print(
                "[TASTE-LINT] "
                f"severity={issue['severity']} | "
                f"rule={issue['rule']} | "
                f"violation={issue['violation']} | "
                f"remediation={issue['remediation']} | "
                f"doc_link={DOC_LINK}"
            )
        return 1

    print(f"[OK] taste invariants validated (scope={args.severity})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
