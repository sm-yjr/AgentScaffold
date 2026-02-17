#!/usr/bin/env python3
"""Stop isolated worktree dev server and optionally remove worktree."""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Stop isolated worktree")
    parser.add_argument("--task", required=True)
    parser.add_argument("--remove-worktree", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    task_dir = root / ".worktrees" / args.task
    state_path = task_dir / "state.json"
    if not state_path.exists():
        print(f"[WARN] no state file found for task '{args.task}'")
        return 0

    state = json.loads(state_path.read_text(encoding="utf-8"))
    pid = int(state.get("pid", 0) or 0)
    if pid > 0:
        try:
            os.killpg(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass

    if args.remove_worktree:
        repo_path = state.get("path", "")
        if repo_path:
            subprocess.run(["git", "worktree", "remove", "--force", repo_path], cwd=str(root), check=False)

    state_path.unlink(missing_ok=True)
    print(json.dumps({"task": args.task, "stopped": True, "removed": args.remove_worktree}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
