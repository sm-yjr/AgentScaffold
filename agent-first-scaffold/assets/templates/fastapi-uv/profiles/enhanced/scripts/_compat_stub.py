#!/usr/bin/env python3
"""Compatibility stub for fastapi enhanced script entrypoints."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def build_payload(tool: str) -> dict[str, object]:
    return {
        "tool": tool,
        "status": "not_implemented",
        "message": f"{tool} is a compatibility stub in fastapi enhanced.",
        "capability_level": "compatibility_stub",
        "profile": "fastapi-uv/enhanced",
        "remediation": "Use the Next.js enhanced profile for full harness automation, or implement project-specific adapters here.",
        "next_steps": [
            "Read docs/references/harness-skills.md for capability boundaries.",
            "Implement a project-specific adapter behind the same CLI entrypoint.",
        ],
    }


def main(tool_name: str | None = None) -> int:
    parser = argparse.ArgumentParser(description="FastAPI enhanced compatibility stub")
    parser.add_argument("--report", default="stdout")
    args, _ = parser.parse_known_args()

    tool = tool_name or Path(__file__).stem
    payload = build_payload(tool)

    if args.report == "stdout":
        print(json.dumps(payload, indent=2))
        return 0

    out = Path(args.report).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
