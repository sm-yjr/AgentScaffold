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
    parser.add_argument("--issue", default="")
    parser.add_argument("--pr", default="")
    parser.add_argument("--tracker", default="docs/exec-plans/tech-debt-tracker.md")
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
    links: list[str] = []
    if args.issue:
        links.append(f"- Issue: {args.issue}")
    if args.pr:
        links.append(f"- PR: {args.pr}")
    if not links:
        links.append("- Pending")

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
                "## Links",
                *links,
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

    tracker_path = root / args.tracker
    if tracker_path.exists():
        tracker_text = tracker_path.read_text(encoding="utf-8")
        if f"| {args.title} |" not in tracker_text:
            row = f"| {args.title} | exec-plan | medium | {args.owner} | open |"
            with tracker_path.open("a", encoding="utf-8") as handle:
                handle.write(f"{row}\n")

    print(f"[OK] created {readme.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
