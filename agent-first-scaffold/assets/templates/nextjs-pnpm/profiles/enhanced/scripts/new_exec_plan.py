#!/usr/bin/env python3
"""Create a new execution plan artifact under docs/exec-plans/active."""

from __future__ import annotations

import argparse
import re
from datetime import date
from pathlib import Path


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "plan"


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a new execution plan")
    parser.add_argument("--title", required=True)
    parser.add_argument("--slug", default="")
    parser.add_argument("--owner", default="engineering")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    slug = args.slug or slugify(args.title)
    plan_dir = root / "docs" / "exec-plans" / "active" / slug
    readme = plan_dir / "README.md"
    if readme.exists():
        print(f"[ERROR] plan already exists: {readme}")
        return 1

    plan_dir.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    readme.write_text(
        "\n".join(
            [
                "---",
                f"owner: {args.owner}",
                f"last_verified: {today}",
                "---",
                "",
                f"# {args.title}",
                "",
                "## Scope",
                "",
                "## Progress Log",
                f"- {today}: plan created",
                "",
                "## Decision Log",
                "- Pending",
                "",
                "## Acceptance",
                "- Pending",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(f"[OK] created {readme.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
