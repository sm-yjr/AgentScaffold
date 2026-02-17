#!/usr/bin/env python3
"""Sync throughput follow-up artifact into PR-ready markdown."""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync follow-up markdown for PR")
    parser.add_argument("--followup", default=".codex/followups/noncritical-checks.md")
    parser.add_argument("--output", default="")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    followup = root / args.followup
    if not followup.exists():
        print("[OK] no follow-up file found")
        return 0

    content = followup.read_text(encoding="utf-8")
    wrapped = "\n".join(["## Synced Follow-ups", "", content.strip(), ""])

    if args.output:
        out = Path(args.output).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(wrapped, encoding="utf-8")
        print(f"[OK] wrote {out}")
    else:
        print(wrapped)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
