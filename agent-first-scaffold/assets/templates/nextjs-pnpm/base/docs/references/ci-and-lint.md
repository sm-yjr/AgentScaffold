---
owner: developer-experience
last_verified: {{GENERATED_DATE}}
---

# CI and Lint Reference

Source workflow: `.github/workflows/ci.yml`

CI runs:

1. `actions/setup-python@v5` with `python-version: "3.12"`
2. `pnpm install --frozen-lockfile`
3. `pnpm check`
4. `python3 scripts/validate_knowledge_base.py`
5. `python3 scripts/check_architecture_rules.py`
6. `python3 scripts/check_layer_dependencies.py`
7. `python3 scripts/check_ci_docs_sync.py`
8. `python3 scripts/run_non_critical_checks.py --report .codex/reports/noncritical-checks.json`
9. `Append non-critical follow-ups`
10. `Upload non-critical follow-ups`

Lint and formatting rules are intentionally strict and mechanical.

Throughput mode follow-up visibility:

- Follow-up markdown is appended to `$GITHUB_STEP_SUMMARY` when present.
- `.codex/followups/` is uploaded as CI artifact (`noncritical-followups`).

Enhanced maintenance jobs:

- `.github/workflows/doc-gardening.yml` runs `scripts/doc_gardening.py --write` and creates a PR.
- `.github/workflows/quality-grade-refresh.yml` runs `scripts/quality_grade_refresh.py --write --max-age-days 7` and creates a PR.
- Both jobs gate automerge with `scripts/check_automerge_allowlist.py`.
