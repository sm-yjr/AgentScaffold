#!/usr/bin/env python3
"""Close an active execution plan and archive it under docs/exec-plans/completed."""

from __future__ import annotations

import argparse
import shutil
from datetime import date
from pathlib import Path


def has_non_pending_decision_log(text: str) -> bool:
    lines = text.splitlines()
    start = -1
    for idx, line in enumerate(lines):
        if line.strip().lower() == "## decision log":
            start = idx + 1
            break
    if start == -1:
        return False

    section: list[str] = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        section.append(line.strip())

    for line in section:
        if not line.startswith("-"):
            continue
        if "pending" in line.lower():
            continue
        return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Close an active execution plan")
    parser.add_argument("--slug", required=True)
    parser.add_argument("--note", default="closed")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    active_readme = root / "docs" / "exec-plans" / "active" / args.slug / "README.md"
    if not active_readme.exists():
        print(f"[ERROR] active plan not found: {active_readme.relative_to(root)}")
        return 1

    text = active_readme.read_text(encoding="utf-8")
    if "decision log" not in text.lower():
        print("[ERROR] active plan must contain a Decision Log section before closing")
        return 1
    if not has_non_pending_decision_log(text):
        print("[ERROR] active plan Decision Log must include at least one non-pending bullet")
        return 1

    completed_dir = root / "docs" / "exec-plans" / "completed"
    completed_dir.mkdir(parents=True, exist_ok=True)
    target = completed_dir / f"{args.slug}.md"
    trailer = f"\n\n## Closure\n- {date.today().isoformat()}: {args.note}\n"
    target.write_text(text.rstrip() + trailer, encoding="utf-8")
    shutil.rmtree(active_readme.parent)
    print(f"[OK] archived to {target.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
