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


def parse_json_payload(raw: str) -> dict[str, object] | None:
    content = raw.strip()
    if not content:
        return None
    try:
        payload = json.loads(content)
        return payload if isinstance(payload, dict) else None
    except json.JSONDecodeError:
        pass

    for line in reversed([item.strip() for item in raw.splitlines() if item.strip()]):
        try:
            payload = json.loads(line)
            if isinstance(payload, dict):
                return payload
        except json.JSONDecodeError:
            continue
    return None


def start_observability(root: Path, task: str) -> tuple[dict[str, object] | None, dict[str, object] | None]:
    cmd = ["bash", "scripts/obs_up.sh", "--task", task]
    result = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, check=False)
    combined_output = "\n".join(
        chunk for chunk in [result.stdout.strip(), result.stderr.strip()] if chunk
    ).strip()
    payload = parse_json_payload(combined_output)

    if result.returncode != 0:
        error_payload: dict[str, object] = {
            "error": "failed to start observability stack",
            "task": task,
            "obs_command": " ".join(cmd),
            "obs_up_rc": result.returncode,
        }
        if payload:
            error_payload["obs_up"] = payload
        else:
            error_payload["obs_up_output"] = combined_output[-4000:]
        return None, error_payload

    if not payload:
        return None, {
            "error": "obs_up returned non-json output",
            "task": task,
            "obs_command": " ".join(cmd),
            "obs_up_output": combined_output[-4000:],
            "remediation": "Inspect scripts/obs_up.sh and ensure it prints a single JSON payload to stdout.",
        }

    ports = payload.get("ports")
    otlp_port_raw = ports.get("otlp_grpc") if isinstance(ports, dict) else None
    try:
        otlp_port = int(otlp_port_raw)
    except (TypeError, ValueError):
        otlp_port = 0
    if otlp_port <= 0:
        return None, {
            "error": "obs_up payload is missing a valid ports.otlp_grpc value",
            "task": task,
            "obs_up": payload,
            "remediation": "Ensure scripts/obs_up.sh records otlp_grpc in the output JSON state.",
        }

    return payload, None


def build_otel_env(obs_state: dict[str, object], task: str) -> dict[str, str]:
    ports = obs_state.get("ports", {})
    otlp_port = int(ports.get("otlp_grpc", 4317)) if isinstance(ports, dict) else 4317
    obs_task = str(obs_state.get("task", task))
    otel_endpoint = f"http://127.0.0.1:{otlp_port}"

    existing_attrs = os.environ.get("OTEL_RESOURCE_ATTRIBUTES", "").strip(",")
    harness_attrs = ",".join(
        [
            f"service.instance.id={task}",
            "service.namespace=codex",
            f"codex.task={task}",
            f"codex.obs_task={obs_task}",
        ]
    )
    resource_attrs = f"{existing_attrs},{harness_attrs}" if existing_attrs else harness_attrs

    return {
        "OTEL_EXPORTER_OTLP_ENDPOINT": otel_endpoint,
        "OTEL_EXPORTER_OTLP_INSECURE": "true",
        "OTEL_SERVICE_NAME": os.environ.get("OTEL_SERVICE_NAME", f"fastapi-dev-{task}"),
        "OTEL_RESOURCE_ATTRIBUTES": resource_attrs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Start isolated worktree + dev server")
    parser.add_argument("--task", required=True)
    parser.add_argument("--branch", default="")
    parser.add_argument("--base", default="HEAD")
    parser.add_argument(
        "--with-obs",
        action="store_true",
        help="Start task-scoped observability stack before launching the dev server.",
    )
    parser.add_argument(
        "--obs-task",
        default="",
        help="Bind to observability stack state for this task name (implies --with-obs).",
    )
    parser.add_argument("--start-cmd", default="uv run uvicorn app.main:app --port {port} --reload")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--ready-url", default="http://127.0.0.1:{port}/health")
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
    worktree_created = False
    branch_created = False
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
            branch_created = True
        result = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, check=False)
        if result.returncode != 0:
            print(result.stdout)
            print(result.stderr)
            return result.returncode
        worktree_created = True

    port = args.port or find_free_port()
    start_cmd = args.start_cmd.format(port=port)
    ready_url = args.ready_url.format(port=port)
    obs_state = None
    otel_env: dict[str, str] = {}

    if args.with_obs or args.obs_task:
        obs_task = args.obs_task or args.task
        obs_state, obs_error = start_observability(root, obs_task)
        if obs_error:
            if worktree_created:
                subprocess.run(
                    ["git", "worktree", "remove", "--force", str(repo_dir)],
                    cwd=str(root),
                    capture_output=True,
                    text=True,
                    check=False,
                )
            if branch_created:
                subprocess.run(
                    ["git", "branch", "-D", branch],
                    cwd=str(root),
                    capture_output=True,
                    text=True,
                    check=False,
                )
            try:
                task_dir.rmdir()
            except OSError:
                pass
            print(json.dumps(obs_error, indent=2))
            return 1
        otel_env = build_otel_env(obs_state or {}, args.task)

    launch_env = os.environ.copy()
    launch_env.update(otel_env)
    with log_path.open("a", encoding="utf-8") as log_handle:
        log_handle.write(f"[{datetime.now(timezone.utc).isoformat()}] launching: {start_cmd}\n")
        if otel_env:
            log_handle.write(
                f"[{datetime.now(timezone.utc).isoformat()}] otel endpoint: {otel_env['OTEL_EXPORTER_OTLP_ENDPOINT']}\n"
            )
        proc = subprocess.Popen(
            start_cmd,
            cwd=str(repo_dir),
            shell=True,
            env=launch_env,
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
    if obs_state:
        obs_ports = obs_state.get("ports") if isinstance(obs_state.get("ports"), dict) else {}
        state["obs"] = {
            "enabled": True,
            "task": obs_state.get("task", args.task),
            "project": obs_state.get("project"),
            "ports": obs_ports,
            "otel_exporter_otlp_endpoint": otel_env.get("OTEL_EXPORTER_OTLP_ENDPOINT"),
            "otel_service_name": otel_env.get("OTEL_SERVICE_NAME"),
            "otel_resource_attributes": otel_env.get("OTEL_RESOURCE_ATTRIBUTES"),
        }
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(state, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
