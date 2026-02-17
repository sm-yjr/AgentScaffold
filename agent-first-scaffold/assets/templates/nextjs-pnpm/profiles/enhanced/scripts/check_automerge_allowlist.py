#!/usr/bin/env python3
"""Allow automerge only when changed files match safe patterns."""

from __future__ import annotations

import argparse
import fnmatch
import json
import subprocess
from pathlib import Path


DEFAULT_ALLOWLIST = ["docs/**", ".codex/reports/**", "docs/*", ".codex/reports/*"]


def git_changed_files(root: Path) -> list[str]:
    tracked = subprocess.run(["git", "diff", "--name-only"], cwd=str(root), capture_output=True, text=True, check=False)
    staged = subprocess.run(["git", "diff", "--name-only", "--cached"], cwd=str(root), capture_output=True, text=True, check=False)
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=str(root), capture_output=True, text=True, check=False)
    combined = tracked.stdout.splitlines() + staged.stdout.splitlines() + untracked.stdout.splitlines()
    return sorted({line.strip() for line in combined if line.strip()})


def matches_any(path: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatch(path, pattern) for pattern in patterns)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check automerge allowlist")
    parser.add_argument("--allow", default=",".join(DEFAULT_ALLOWLIST))
    parser.add_argument("--paths", default="", help="Optional comma-separated path list")
    parser.add_argument("--report", default="stdout")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    allowlist = [item.strip() for item in args.allow.split(",") if item.strip()]
    paths = [item.strip() for item in args.paths.split(",") if item.strip()] if args.paths else git_changed_files(root)

    disallowed = [p for p in paths if not matches_any(p, allowlist)]
    report = {
        "tool": "check_automerge_allowlist",
        "allowlist": allowlist,
        "paths": paths,
        "allowed": len(disallowed) == 0,
        "disallowed": disallowed,
    }

    payload = json.dumps(report, indent=2)
    if args.report == "stdout":
        print(payload)
    else:
        out = Path(args.report).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload + "\n", encoding="utf-8")

    return 0 if len(disallowed) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
