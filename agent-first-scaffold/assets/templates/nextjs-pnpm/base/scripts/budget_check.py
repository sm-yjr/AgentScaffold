#!/usr/bin/env python3
"""Evaluate performance budgets and emit merge-mode aware reports."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def load_merge_mode(root: Path) -> str:
    cfg_path = root / "scaffold.config.json"
    if not cfg_path.exists():
        return "strict"
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return "strict"
    mode = cfg.get("mergeMode", "strict")
    return mode if mode in {"strict", "throughput"} else "strict"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check startup/trace budgets")
    parser.add_argument("--task", default="", help="Worktree task id")
    parser.add_argument("--state", default="", help="Optional explicit worktree state.json path")
    parser.add_argument("--budgets", default="docs/quality/budgets.json")
    parser.add_argument("--mode", choices=["strict", "throughput"], default="")
    parser.add_argument("--mock", action="store_true", help="Mock observability queries")
    parser.add_argument("--report", default=".codex/reports/budgets.json")
    parser.add_argument("--followup", default=".codex/followups/budgets.md")
    return parser.parse_args()


def resolve_output_path(root: Path, raw: str) -> Path:
    candidate = Path(raw).expanduser()
    if candidate.is_absolute():
        return candidate.resolve()
    return (root / candidate).resolve()


def write_json_report(root: Path, destination: str, payload: dict[str, object]) -> None:
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    if destination == "stdout":
        print(text)
        return
    out = resolve_output_path(root, destination)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + "\n", encoding="utf-8")


def load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_budgets(root: Path, raw_path: str) -> dict[str, object]:
    path = resolve_output_path(root, raw_path)
    if not path.exists():
        raise FileNotFoundError(f"budgets config not found: {path}")
    return load_json(path)


def resolve_state_path(root: Path, task: str, raw_state: str) -> Path | None:
    if raw_state:
        path = resolve_output_path(root, raw_state)
        return path if path.exists() else None
    if not task:
        return None
    path = root / ".worktrees" / task / "state.json"
    return path if path.exists() else None


def extract_max_span_ms(value: object) -> float | None:
    max_value: float | None = None
    if isinstance(value, dict):
        for key, item in value.items():
            lower = key.lower()
            candidate: float | None = None
            if isinstance(item, (int, float)):
                if lower in {"durationms", "duration_ms", "span_ms", "maxspanms", "max_span_ms"}:
                    candidate = float(item)
                elif lower in {"durationnanos", "duration_ns", "spanns", "span_ns"}:
                    candidate = float(item) / 1_000_000.0
                elif lower in {"duration", "span"} and float(item) > 10_000:
                    candidate = float(item) / 1_000_000.0
            if candidate is not None:
                max_value = candidate if max_value is None else max(max_value, candidate)
            nested = extract_max_span_ms(item)
            if nested is not None:
                max_value = nested if max_value is None else max(max_value, nested)
    elif isinstance(value, list):
        for item in value:
            nested = extract_max_span_ms(item)
            if nested is not None:
                max_value = nested if max_value is None else max(max_value, nested)
    return max_value


def evaluate_startup_budget(startup_budget: object, state_path: Path | None) -> dict[str, object]:
    threshold = None
    if isinstance(startup_budget, dict):
        raw = startup_budget.get("max_boot_ms")
        if isinstance(raw, (int, float)):
            threshold = float(raw)

    check = {
        "id": "startup_boot_ms",
        "metric": "startup.boot_ms",
        "threshold_ms": threshold,
        "observed_ms": None,
        "status": "skipped",
        "details": "",
    }

    if threshold is None:
        check["details"] = "missing startup.max_boot_ms in budgets config"
        return check
    if state_path is None:
        check["details"] = "missing worktree state; pass --task <task> or --state <path>"
        return check

    try:
        state = load_json(state_path)
    except Exception as exc:
        check["details"] = f"failed to read state file: {exc}"
        return check

    raw_boot = state.get("boot_ms")
    if not isinstance(raw_boot, (int, float)):
        check["details"] = "worktree state missing numeric boot_ms"
        return check

    observed = float(raw_boot)
    check["observed_ms"] = observed
    check["status"] = "ok" if observed <= threshold else "violation"
    check["details"] = f"boot_ms={int(observed)}ms, threshold={int(threshold)}ms"
    return check


def evaluate_trace_budget(
    root: Path,
    trace_budget: object,
    task: str,
    mock: bool,
) -> dict[str, object]:
    threshold = None
    query = ""
    if isinstance(trace_budget, dict):
        raw = trace_budget.get("max_span_ms")
        if isinstance(raw, (int, float)):
            threshold = float(raw)
        maybe_query = trace_budget.get("query")
        if isinstance(maybe_query, str):
            query = maybe_query.strip()

    check = {
        "id": "trace_max_span_ms",
        "metric": "trace.max_span_ms",
        "threshold_ms": threshold,
        "observed_ms": None,
        "status": "skipped",
        "details": "",
    }

    if threshold is None:
        check["details"] = "missing trace.max_span_ms in budgets config"
        return check
    if not query:
        check["details"] = "missing trace.query in budgets config"
        return check
    if not task:
        check["details"] = "missing --task for trace budget query"
        return check

    if mock:
        observed = max(threshold - 100.0, 0.0)
        check["observed_ms"] = observed
        check["status"] = "ok" if observed <= threshold else "violation"
        check["details"] = "mock trace measurement"
        return check

    with tempfile.NamedTemporaryFile(prefix="budget-trace-", suffix=".json", delete=False) as handle:
        tmp_path = Path(handle.name)

    command = [
        sys.executable,
        "scripts/obs_query.py",
        "--task",
        task,
        "--kind",
        "traceql",
        "--query",
        query,
        "--report",
        str(tmp_path),
    ]
    result = subprocess.run(command, cwd=str(root), capture_output=True, text=True, check=False)
    if result.returncode != 0:
        output = (result.stdout + "\n" + result.stderr).strip()
        check["details"] = f"trace query failed: {output[:280] or 'no output'}"
        return check

    try:
        payload = load_json(tmp_path)
    except Exception as exc:
        check["details"] = f"failed to parse trace report: {exc}"
        return check
    finally:
        tmp_path.unlink(missing_ok=True)

    measured = extract_max_span_ms(payload.get("data"))
    if measured is None:
        check["details"] = "trace query returned no parseable span duration"
        return check

    check["observed_ms"] = measured
    check["status"] = "ok" if measured <= threshold else "violation"
    check["details"] = f"max_span_ms={int(measured)}ms, threshold={int(threshold)}ms"
    return check


def write_followup(root: Path, raw_path: str, mode: str, checks: list[dict[str, object]]) -> Path:
    followup_path = resolve_output_path(root, raw_path)
    followup_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Budget Follow-ups",
        "",
        f"Merge mode is `{mode}`; at least one performance budget is above threshold.",
        "",
    ]
    for check in checks:
        if check.get("status") != "violation":
            continue
        lines.append(f"- **{check['id']}**: {check.get('details', 'no details')}")
    lines.append("")
    followup_path.write_text("\n".join(lines), encoding="utf-8")
    return followup_path


def main() -> int:
    args = parse_args()
    root = Path(__file__).resolve().parents[1]
    mode = args.mode or load_merge_mode(root)

    try:
        budgets = load_budgets(root, args.budgets)
    except Exception as exc:
        report = {
            "tool": "budget_check",
            "mode": mode,
            "task": args.task or None,
            "error": str(exc),
        }
        write_json_report(root, args.report, report)
        return 1

    startup_budget = budgets.get("startup", {})
    trace_budget = budgets.get("trace", {})
    state_path = resolve_state_path(root, args.task, args.state)

    checks = [
        evaluate_startup_budget(startup_budget, state_path),
        evaluate_trace_budget(root, trace_budget, args.task, args.mock),
    ]
    violations = [check for check in checks if check.get("status") == "violation"]
    skipped = [check for check in checks if check.get("status") == "skipped"]
    overall_ok = len(violations) == 0

    followup_path = None
    if violations:
        followup_path = write_followup(root, args.followup, mode, checks)

    report = {
        "tool": "budget_check",
        "mode": mode,
        "mock": args.mock,
        "task": args.task or None,
        "budgetsPath": str(resolve_output_path(root, args.budgets)),
        "statePath": str(state_path) if state_path else None,
        "summary": {
            "totalChecks": len(checks),
            "violations": len(violations),
            "skipped": len(skipped),
            "overall_ok": overall_ok,
        },
        "checks": checks,
        "followupPath": str(followup_path.relative_to(root)) if followup_path else None,
    }
    write_json_report(root, args.report, report)

    if overall_ok:
        print("[OK] performance budgets are within thresholds")
        return 0
    if mode == "throughput":
        print("[WARN] budget violations recorded for throughput mode follow-up")
        return 0
    print("[ERROR] budget violations detected in strict mode")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
