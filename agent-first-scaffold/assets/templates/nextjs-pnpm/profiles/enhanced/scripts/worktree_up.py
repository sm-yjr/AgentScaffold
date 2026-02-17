#!/usr/bin/env python3
"""Create an isolated worktree, start dev server, and write state metadata."""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def find_free_port(start: int = 3000, end: int = 3999) -> int:
    import socket

    for port in range(start, end + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("no free port available")


def branch_exists(root: Path, branch: str) -> bool:
    result = subprocess.run(
        ["git", "show-ref", "--verify", f"refs/heads/{branch}"],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0


def has_head_commit(root: Path) -> bool:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0


def resolve_commit(root: Path, ref: str) -> str:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", ref],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def wait_for_http_ready(url: str, timeout_sec: int) -> tuple[bool, str]:
    deadline = time.monotonic() + max(timeout_sec, 1)
    last_error = "startup probe timed out"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2):
                return True, ""
        except urllib.error.HTTPError:
            # HTTP error means server process is up and reachable.
            return True, ""
        except Exception as exc:  # pragma: no cover - network race path
            last_error = str(exc)
            time.sleep(1)
    return False, last_error


def main() -> int:
    parser = argparse.ArgumentParser(description="Start isolated worktree + dev server")
    parser.add_argument("--task", required=True)
    parser.add_argument("--branch", default="")
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("--start-cmd", default="pnpm dev -- --port {port}")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--ready-url", default="http://127.0.0.1:{port}")
    parser.add_argument("--ready-timeout", type=int, default=90)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    task_dir = root / ".worktrees" / args.task
    repo_dir = task_dir / "repo"
    log_path = task_dir / "dev.log"
    state_path = task_dir / "state.json"
    task_dir.mkdir(parents=True, exist_ok=True)

    if state_path.exists():
        print(state_path.read_text(encoding="utf-8"))
        return 0

    branch = args.branch or f"codex/{args.task}"
    if repo_dir.exists() and (repo_dir / ".git").exists():
        pass
    else:
        if branch_exists(root, branch):
            cmd = ["git", "worktree", "add", str(repo_dir), branch]
        else:
            if not has_head_commit(root):
                remediation = (
                    "git add -A && "
                    "git -c user.name='Codex Scaffold' -c user.email='codex-scaffold@local' "
                    "commit -m 'chore: initial scaffold'"
                )
                print(
                    json.dumps(
                        {
                            "error": "repository has no HEAD commit; worktree cannot be created",
                            "remediation": remediation,
                            "task": args.task,
                        },
                        indent=2,
                    )
                )
                return 2
            cmd = ["git", "worktree", "add", str(repo_dir), "-b", branch, args.base]
        result = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, check=False)
        if result.returncode != 0:
            print(result.stdout)
            print(result.stderr)
            return result.returncode

    port = args.port or find_free_port()
    start_cmd = args.start_cmd.format(port=port)
    ready_url = args.ready_url.format(port=port)

    with log_path.open("a", encoding="utf-8") as log_handle:
        log_handle.write(f"[{datetime.now(timezone.utc).isoformat()}] launching: {start_cmd}\n")
        proc = subprocess.Popen(
            start_cmd,
            cwd=str(repo_dir),
            shell=True,
            stdout=log_handle,
            stderr=log_handle,
            preexec_fn=os.setsid,
        )

    start_probe = time.monotonic()
    ready, probe_error = wait_for_http_ready(ready_url, args.ready_timeout)
    boot_ms = int((time.monotonic() - start_probe) * 1000)
    if not ready:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        print(
            json.dumps(
                {
                    "error": "dev server did not become ready before timeout",
                    "task": args.task,
                    "ready_url": ready_url,
                    "ready_timeout_sec": args.ready_timeout,
                    "probe_error": probe_error,
                    "log": str(log_path),
                },
                indent=2,
            )
        )
        return 1

    state = {
        "task": args.task,
        "branch": branch,
        "path": str(repo_dir),
        "base_ref": args.base,
        "base_commit": resolve_commit(root, args.base),
        "port": port,
        "ready_url": ready_url,
        "ready_timeout_sec": args.ready_timeout,
        "pid": proc.pid,
        "log": str(log_path),
        "boot_ms": boot_ms,
        "repo_commit": resolve_commit(repo_dir, "HEAD"),
        "started_at": datetime.now(timezone.utc).isoformat(),
    }
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(state, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
