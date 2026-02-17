#!/usr/bin/env python3
"""Classify CI failures from gh logs or local log files."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


RULES = [
    ("lint", ["eslint", "ruff", "lint", "format --check"], "Run lint command from CI locally"),
    ("test", ["pytest", "vitest", "test failed", "assert"], "Run test command from CI locally"),
    ("deps", ["frozen-lockfile", "uv sync", "pnpm install", "lockfile"], "Re-sync dependencies with frozen lockfile"),
    ("flake", ["timeout", "flaky", "network", "retry"], "Re-run job and isolate nondeterministic step"),
    ("env", ["permission denied", "not found", "missing env", "authentication"], "Check workflow permissions and required secrets"),
]


def load_log(run_id: str, log_file: str, root: Path) -> str:
    if log_file:
        return Path(log_file).expanduser().resolve().read_text(encoding="utf-8")
    if run_id:
        result = subprocess.run(["gh", "run", "view", run_id, "--log"], cwd=str(root), capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or "failed to fetch run logs")
        return result.stdout
    raise ValueError("either --run-id or --log-file is required")


def classify(text: str) -> dict[str, object]:
    lower = text.lower()
    for category, needles, remediation in RULES:
        if any(needle in lower for needle in needles):
            return {
                "category": category,
                "confidence": "medium",
                "remediation": remediation,
            }
    return {
        "category": "unknown",
        "confidence": "low",
        "remediation": "Inspect logs manually and add a new triage rule.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Triage CI failures")
    parser.add_argument("--run-id", default="")
    parser.add_argument("--log-file", default="")
    parser.add_argument("--report", default=".codex/reports/ci-triage.json")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]

    try:
        log_text = load_log(args.run_id, args.log_file, root)
        triage = classify(log_text)
        report = {
            "tool": "ci_triage",
            "run_id": args.run_id or None,
            "category": triage["category"],
            "confidence": triage["confidence"],
            "remediation": triage["remediation"],
            "suggested_repro": [
                "pnpm check",
                "python3 scripts/validate_knowledge_base.py",
                "python3 scripts/check_architecture_rules.py",
            ],
        }
    except Exception as exc:
        report = {
            "tool": "ci_triage",
            "error": str(exc),
        }
        out = Path(args.report).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 1

    out = Path(args.report).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
