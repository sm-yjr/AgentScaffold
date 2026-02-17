#!/usr/bin/env python3
"""Classify CI failures from gh logs or local log files."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


RULES = [
    {
        "category": "lint",
        "needles": ["eslint", "ruff", "lint", "format --check", "prettier"],
        "confidence": "high",
        "remediation": "Run lints locally and apply deterministic formatting fixes.",
        "actions": [
            "uv run ruff check .",
            "uv run ruff format --check .",
            "python3 scripts/check_architecture_rules.py",
            "python3 scripts/check_layer_dependencies.py",
        ],
    },
    {
        "category": "test",
        "needles": ["pytest", "vitest", "test failed", "assertionerror", "failing tests"],
        "confidence": "high",
        "remediation": "Reproduce failing tests locally and patch behavior or fixtures.",
        "actions": [
            "uv run pytest",
            "python3 scripts/validate_knowledge_base.py",
        ],
    },
    {
        "category": "deps",
        "needles": ["frozen-lockfile", "uv sync", "pnpm install", "lockfile", "dependency"],
        "confidence": "medium",
        "remediation": "Re-sync dependencies with lockfile constraints and rerun checks.",
        "actions": [
            "uv sync --frozen --dev",
            "make check",
        ],
    },
    {
        "category": "flake",
        "needles": ["timeout", "flaky", "network", "econnreset", "retry"],
        "confidence": "medium",
        "remediation": "Treat as flake candidate; rerun failed jobs and track a follow-up task.",
        "actions": [
            "gh run rerun --failed <run-id>",
            "Document flaky signature in .codex/followups/ci.md",
        ],
    },
    {
        "category": "env",
        "needles": ["permission denied", "not found", "missing env", "authentication", "forbidden"],
        "confidence": "medium",
        "remediation": "Validate workflow permissions and required secrets/config.",
        "actions": [
            "Check .github/workflows permissions block",
            "Verify required secrets and environment variables",
        ],
    },
]


def load_log(run_id: str, log_file: str, root: Path) -> str:
    if log_file:
        return Path(log_file).expanduser().resolve().read_text(encoding="utf-8")
    if run_id:
        result = subprocess.run(
            ["gh", "run", "view", run_id, "--log"],
            cwd=str(root),
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or "failed to fetch run logs")
        return result.stdout
    raise ValueError("either --run-id or --log-file is required")


def classify(text: str) -> dict[str, object]:
    lower = text.lower()
    for rule in RULES:
        if any(needle in lower for needle in rule["needles"]):
            return rule
    return {
        "category": "unknown",
        "confidence": "low",
        "remediation": "Inspect logs manually and add a new triage rule.",
        "actions": ["Inspect failing job logs", "Capture findings in .codex/followups/ci.md"],
    }


def maybe_rerun_failed(root: Path, run_id: str) -> tuple[bool, str]:
    if not run_id:
        return False, "run id missing; cannot rerun failed jobs"
    result = subprocess.run(
        ["gh", "run", "rerun", "--failed", run_id],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        return True, result.stdout.strip() or "rerun queued"
    return False, result.stderr.strip() or result.stdout.strip() or "rerun command failed"


def write_followup(path: Path, report: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    actions = report.get("suggested_actions", [])
    lines = [
        "# CI Follow-ups",
        "",
        f"- Category: `{report.get('category')}`",
        f"- Confidence: `{report.get('confidence')}`",
        f"- Run ID: `{report.get('run_id')}`",
        "",
        "## Remediation",
        f"- {report.get('remediation')}",
        "",
        "## Next Actions",
    ]
    if isinstance(actions, list) and actions:
        lines.extend([f"- [ ] {action}" for action in actions])
    else:
        lines.append("- [ ] Investigate logs manually")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Triage CI failures")
    parser.add_argument("--run-id", default="")
    parser.add_argument("--log-file", default="")
    parser.add_argument("--report", default=".codex/reports/ci-triage.json")
    parser.add_argument("--followup", default=".codex/followups/ci.md")
    parser.add_argument("--rerun-failed", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]

    try:
        log_text = load_log(args.run_id, args.log_file, root)
        triage = classify(log_text)
        rerun = {"attempted": False, "ok": False, "message": "not requested"}
        if args.rerun_failed:
            rerun_ok, rerun_message = maybe_rerun_failed(root, args.run_id)
            rerun = {"attempted": True, "ok": rerun_ok, "message": rerun_message}

        report = {
            "tool": "ci_triage",
            "run_id": args.run_id or None,
            "category": triage["category"],
            "confidence": triage["confidence"],
            "remediation": triage["remediation"],
            "suggested_actions": triage["actions"],
            "suggested_repro": [
                "make check",
                "python3 scripts/validate_knowledge_base.py",
                "python3 scripts/check_architecture_rules.py",
                "python3 scripts/check_layer_dependencies.py",
            ],
            "rerun": rerun,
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

    followup_path = Path(args.followup).expanduser()
    if not followup_path.is_absolute():
        followup_path = (root / followup_path).resolve()
    write_followup(followup_path, report)

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
