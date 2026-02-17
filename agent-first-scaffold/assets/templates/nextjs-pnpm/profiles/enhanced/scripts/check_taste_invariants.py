#!/usr/bin/env python3
"""Validate taste invariants for agent-generated code."""

from __future__ import annotations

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


def emit(rule: str, violation: str, remediation: str) -> str:
    return f"rule={rule} | violation={violation} | remediation={remediation} | doc_link={DOC_LINK}"


def should_scan(path: Path) -> bool:
    if path.suffix not in SCAN_SUFFIXES:
        return False
    return not any(part in SKIP_DIRS for part in path.parts)


def validate_source_file(path: Path, root: Path, errors: list[str]) -> None:
    rel = path.relative_to(root).as_posix()
    content = path.read_text(encoding="utf-8", errors="ignore")
    lines = content.splitlines()

    if len(lines) > MAX_SOURCE_LINES:
        errors.append(
            emit(
                "taste.file_size",
                f"{rel} has {len(lines)} lines (limit {MAX_SOURCE_LINES})",
                "Split the file into smaller modules so change intent remains legible.",
            )
        )

    if ": any" in content or "as any" in content:
        errors.append(
            emit(
                "taste.no_any",
                f"{rel} uses 'any'",
                "Replace 'any' with concrete type or schema-validated boundary type.",
            )
        )

    if "yolo" in content.lower():
        errors.append(
            emit(
                "taste.no_yolo",
                f"{rel} contains YOLO-style marker",
                "Use typed SDKs and explicit boundary validation.",
            )
        )

    if "console.log(" in content:
        errors.append(
            emit(
                "taste.structured_logs",
                f"{rel} uses console.log",
                "Use a structured logger utility instead of ad-hoc console logging.",
            )
        )

    if rel.startswith("app/") and rel.endswith("route.ts"):
        has_handler = any(token in content for token in NEXT_ROUTE_METHOD_TOKENS)
        has_parse = any(token in content for token in BOUNDARY_PARSE_TOKENS)
        if has_handler and not has_parse:
            errors.append(
                emit(
                    "taste.boundary_parse",
                    f"{rel} handles request boundaries without explicit schema parse",
                    "Parse boundary input with zod before using untrusted request payloads.",
                )
            )


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    principles = root / DOC_LINK
    errors: list[str] = []

    if not principles.exists():
        errors.append(
            emit(
                "taste.doc.exists",
                f"Missing {DOC_LINK}",
                "Restore golden principles document in docs/architecture.",
            )
        )
    else:
        text = principles.read_text(encoding="utf-8").lower()
        for token in REQUIRED_TOKENS:
            if token not in text:
                errors.append(
                    emit(
                        "taste.doc.token",
                        f"Golden principles missing token '{token}'",
                        "Add the missing token to keep invariants explicit.",
                    )
                )

    for path in root.rglob("*"):
        if not path.is_file() or not should_scan(path):
            continue
        validate_source_file(path, root, errors)

    if errors:
        for error in errors:
            print(f"[TASTE-LINT] {error}")
        return 1

    print("[OK] taste invariants validated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
