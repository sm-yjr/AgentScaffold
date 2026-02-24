---
owner: reliability-engineering
last_verified: {{GENERATED_DATE}}
---

# Reliability Policy

Related docs: [ARCHITECTURE.md](../ARCHITECTURE.md), [docs/quality/gradecard.md](quality/gradecard.md), [docs/SECURITY.md](SECURITY.md)

## Service Objectives

- Availability objective (starter): `99.5%` monthly for user-facing endpoints.
- Startup objective: `boot_ms <= 800` for worktree startup paths.
- Trace objective: critical journey max span `<= 2000ms`.

Budget definitions live in [docs/quality/budgets.json](quality/budgets.json).

## Mechanical Checks

- `python3 scripts/budget_check.py --mode strict` blocks when performance budgets are exceeded.
- `python3 scripts/budget_check.py --mode throughput` records follow-ups in `.codex/followups/budgets.md`.
- `python3 scripts/run_non_critical_checks.py` includes budget checks in merge-mode aware flow.

## Incident Entry Points

- Triage CI/runtime failures with `python3 scripts/ci_triage.py`.
- Record repair evidence with `python3 scripts/evidence_record.py`.
- Capture corrective work in `docs/exec-plans/tech-debt-tracker.md`.

## Verification

- Re-verify this document whenever SLOs, runtime architecture, or budget thresholds change.
