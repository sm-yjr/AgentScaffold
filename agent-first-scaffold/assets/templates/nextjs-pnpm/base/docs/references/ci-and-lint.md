---
owner: developer-experience
last_verified: {{GENERATED_DATE}}
---

# CI and Lint Reference

Source workflow: [.github/workflows/ci.yml](../../.github/workflows/ci.yml)

CI runs:

1. `actions/setup-python@v5` with `python-version: "3.12"`
2. `pnpm install --frozen-lockfile`
3. `pnpm check`
4. `python3 scripts/validate_knowledge_base.py`
5. `python3 scripts/check_architecture_rules.py`
6. `python3 scripts/check_layer_dependencies.py`
7. `python3 scripts/check_ci_docs_sync.py`
8. `python3 scripts/check_taste_invariants.py --severity hard` (when taste checker exists)
9. `python3 scripts/run_non_critical_checks.py --report .codex/reports/noncritical-checks.json`
10. `Append non-critical follow-ups`
11. `Upload non-critical follow-ups`

Lint and formatting rules are intentionally strict and mechanical.

Throughput mode follow-up visibility:

- Follow-up markdown is appended to `$GITHUB_STEP_SUMMARY` when present.
- `.codex/followups/` is uploaded as CI artifact (`noncritical-followups`).
- Performance budgets are evaluated by `scripts/budget_check.py` via non-critical checks and written to `.codex/reports/budgets.json`.

Taste severity policy:

- Hard taste invariants are blocking in CI.
- Soft taste invariants flow through `run_non_critical_checks.py` and become follow-up tasks in throughput mode.

Enhanced maintenance jobs:

- `.github/workflows/doc-gardening.yml` scans first, then runs `scripts/doc_gardening.py --write` only when findings exist.
- `.github/workflows/quality-grade-refresh.yml` runs `scripts/quality_grade_refresh.py --write --max-age-days 7` and creates a PR.
- Both jobs gate automerge with `scripts/check_automerge_allowlist.py`.

Sync validator: [scripts/check_ci_docs_sync.py](../../scripts/check_ci_docs_sync.py)
