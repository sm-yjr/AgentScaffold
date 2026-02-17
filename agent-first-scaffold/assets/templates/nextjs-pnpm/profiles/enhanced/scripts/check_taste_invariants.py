#!/usr/bin/env python3
"""Validate lightweight taste invariants for agent-generated code."""

from __future__ import annotations

import json
import sys
from pathlib import Path


DOC_LINK = "docs/architecture/golden-principles.md"
REQUIRED_TOKENS = [
    "shared utility",
    "typed sdk",
    "providers",
]


def emit(rule: str, violation: str, remediation: str) -> str:
    return (
        f"rule={rule} | violation={violation} | remediation={remediation} | doc_link={DOC_LINK}"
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

    for path in root.rglob("*.ts"):
        if any(part in {"node_modules", ".next", "dist", "coverage", "docs", "tests"} for part in path.parts):
            continue
        content = path.read_text(encoding="utf-8", errors="ignore")
        if ": any" in content or "as any" in content:
            errors.append(
                emit(
                    "taste.no_any",
                    f"{path.relative_to(root)} uses 'any'",
                    "Replace 'any' with concrete type or schema-validated boundary type.",
                )
            )
        if "yolo" in content.lower():
            errors.append(
                emit(
                    "taste.no_yolo",
                    f"{path.relative_to(root)} contains YOLO-style marker",
                    "Use typed SDKs and explicit boundary validation.",
                )
            )

    if errors:
        for error in errors:
            print(f"[TASTE-LINT] {error}")
        return 1

    print("[OK] taste invariants validated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
