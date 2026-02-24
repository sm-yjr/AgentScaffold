---
owner: developer-experience
last_verified: {{GENERATED_DATE}}
---

# CI and Lint Reference

Source workflow: [.github/workflows/ci.yml](../../.github/workflows/ci.yml)

CI runs:

1. `uv sync --frozen --dev`
2. `uv run ruff check .`
3. `uv run ruff format --check .`
4. `uv run pytest`
5. `python3 scripts/validate_knowledge_base.py`
6. `python3 scripts/check_architecture_rules.py`
7. `python3 scripts/check_layer_dependencies.py`
8. `python3 scripts/check_ci_docs_sync.py`
9. `python3 scripts/run_non_critical_checks.py --report .codex/reports/noncritical-checks.json`
10. `Append non-critical follow-ups`
11. `Upload non-critical follow-ups`

Lint and formatting rules are intentionally strict and mechanical.

Throughput mode follow-up visibility:

- Follow-up markdown is appended to `$GITHUB_STEP_SUMMARY` when present.
- `.codex/followups/` is uploaded as CI artifact (`noncritical-followups`).
- Performance budgets are evaluated by `scripts/budget_check.py` via non-critical checks and written to `.codex/reports/budgets.json`.

Sync validator: [scripts/check_ci_docs_sync.py](../../scripts/check_ci_docs_sync.py)
