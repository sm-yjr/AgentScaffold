#!/usr/bin/env python3
"""Query observability backends (logql/promql/traceql) and emit structured report."""

from __future__ import annotations

import argparse
import json
import urllib.parse
import urllib.request
from pathlib import Path


def write_report(destination: str, report: dict) -> None:
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if destination == "stdout":
        print(payload)
        return
    out = Path(destination).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(payload + "\n", encoding="utf-8")
    print(f"[OK] wrote {out}")


def default_report_path(root: Path, task: str, kind: str) -> str:
    task_bucket = task if task else "global"
    return str((root / ".codex" / "artifacts" / "obs" / task_bucket / f"{kind}-latest.json").resolve())


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=15) as response:
        body = response.read().decode("utf-8")
    return json.loads(body)


def load_task_state(root: Path, task: str) -> dict[str, object]:
    state_path = root / ".codex" / "state" / "obs" / f"{task}.json"
    if not state_path.exists():
        raise FileNotFoundError(f"missing observability state for task '{task}': {state_path}")
    return json.loads(state_path.read_text(encoding="utf-8"))


def resolve_endpoint(kind: str, endpoint: str, task_state: dict[str, object] | None) -> str:
    if endpoint:
        return endpoint

    if task_state:
        ports = task_state.get("ports", {})
        if kind == "promql":
            return f"http://127.0.0.1:{ports.get('prometheus', 9090)}/api/v1/query"
        if kind == "logql":
            return f"http://127.0.0.1:{ports.get('loki', 3100)}/loki/api/v1/query"
        return f"http://127.0.0.1:{ports.get('tempo', 3200)}/api/search"

    if kind == "promql":
        return "http://127.0.0.1:9090/api/v1/query"
    if kind == "logql":
        return "http://127.0.0.1:3100/loki/api/v1/query"
    return "http://127.0.0.1:3200/api/search"


def main() -> int:
    parser = argparse.ArgumentParser(description="Query observability backends")
    parser.add_argument("--kind", required=True, choices=["logql", "promql", "traceql"])
    parser.add_argument("--query", required=True)
    parser.add_argument("--endpoint", default="")
    parser.add_argument("--task", default="")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--report", default="")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    task_state = None
    report_destination = args.report or default_report_path(root, args.task, args.kind)

    try:
        if args.task:
            task_state = load_task_state(root, args.task)
    except Exception as exc:
        report = {
            "tool": "obs_query",
            "mock": False,
            "kind": args.kind,
            "query": args.query,
            "task": args.task,
            "error": str(exc),
        }
        write_report(report_destination, report)
        return 1

    if args.mock:
        report = {
            "tool": "obs_query",
            "mock": True,
            "kind": args.kind,
            "query": args.query,
            "task": args.task or None,
            "data": {"result": [{"value": [0, "1"]}]},
        }
        write_report(report_destination, report)
        return 0

    endpoint = resolve_endpoint(args.kind, args.endpoint, task_state)
    if args.kind in {"promql", "logql"}:
        url = f"{endpoint}?{urllib.parse.urlencode({'query': args.query})}"
    else:
        url = f"{endpoint}?{urllib.parse.urlencode({'q': args.query})}"

    try:
        data = fetch_json(url)
        report = {
            "tool": "obs_query",
            "mock": False,
            "kind": args.kind,
            "query": args.query,
            "task": args.task or None,
            "endpoint": endpoint,
            "data": data,
        }
        write_report(report_destination, report)
        return 0
    except Exception as exc:
        report = {
            "tool": "obs_query",
            "mock": False,
            "kind": args.kind,
            "query": args.query,
            "task": args.task or None,
            "endpoint": endpoint,
            "error": str(exc),
        }
        write_report(report_destination, report)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
