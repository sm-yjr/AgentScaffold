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


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=15) as response:
        body = response.read().decode("utf-8")
    return json.loads(body)


def main() -> int:
    parser = argparse.ArgumentParser(description="Query observability backends")
    parser.add_argument("--kind", required=True, choices=["logql", "promql", "traceql"])
    parser.add_argument("--query", required=True)
    parser.add_argument("--endpoint", default="")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--report", default="stdout")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]

    if args.mock:
        report = {
            "tool": "obs_query",
            "mock": True,
            "kind": args.kind,
            "query": args.query,
            "data": {"result": [{"value": [0, "1"]}]},
        }
        write_report(args.report, report)
        return 0

    if args.kind == "promql":
        endpoint = args.endpoint or "http://127.0.0.1:9090/api/v1/query"
        url = f"{endpoint}?{urllib.parse.urlencode({'query': args.query})}"
    elif args.kind == "logql":
        endpoint = args.endpoint or "http://127.0.0.1:3100/loki/api/v1/query"
        url = f"{endpoint}?{urllib.parse.urlencode({'query': args.query})}"
    else:
        endpoint = args.endpoint or "http://127.0.0.1:3200/api/search"
        url = f"{endpoint}?{urllib.parse.urlencode({'q': args.query})}"

    try:
        data = fetch_json(url)
        report = {
            "tool": "obs_query",
            "mock": False,
            "kind": args.kind,
            "query": args.query,
            "endpoint": endpoint,
            "data": data,
        }
        write_report(args.report, report)
        return 0
    except Exception as exc:
        report = {
            "tool": "obs_query",
            "mock": False,
            "kind": args.kind,
            "query": args.query,
            "endpoint": endpoint,
            "error": str(exc),
        }
        write_report(args.report, report)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
