#!/usr/bin/env python3
"""Generate a standardized PR body for agent-first workflows."""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate PR body")
    parser.add_argument("--title", required=True)
    parser.add_argument("--plan", default="")
    parser.add_argument("--artifacts", default="")
    parser.add_argument("--risks", default="None")
    parser.add_argument("--followups", default=".codex/followups/noncritical-checks.md")
    parser.add_argument("--output", default="")
    args = parser.parse_args()

    body = "\n".join(
        [
            f"# {args.title}",
            "",
            "## What",
            "- Describe the main change here.",
            "",
            "## Why",
            "- Link requirement or bug context.",
            "",
            "## How",
            "- Summarize implementation details.",
            "",
            "## Proof",
            f"- Plan: `{args.plan or 'N/A'}`",
            f"- Artifacts: `{args.artifacts or 'N/A'}`",
            "",
            "## Risks",
            f"- {args.risks}",
            "",
            "## Follow-ups",
            f"- `{args.followups}`",
            "",
        ]
    )

    if args.output:
        out = Path(args.output).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(body + "\n", encoding="utf-8")
        print(f"[OK] wrote {out}")
    else:
        print(body)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
