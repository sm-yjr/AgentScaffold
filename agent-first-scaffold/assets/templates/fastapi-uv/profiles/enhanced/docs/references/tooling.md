---
owner: developer-experience
last_verified: {{GENERATED_DATE}}
---

# Tooling Reference

Related docs: [ARCHITECTURE.md](../../ARCHITECTURE.md), [docs/references/ci-and-lint.md](ci-and-lint.md), [docs/references/harness-skills.md](harness-skills.md), [docs/RELIABILITY.md](../RELIABILITY.md), [docs/SECURITY.md](../SECURITY.md)

Core tools:

- FastAPI
- uv
- Ruff
- pytest

Enhanced profile harness entrypoints:

- scripts/new_exec_plan.py
- scripts/close_exec_plan.py
- scripts/update_docs_index.py
- scripts/worktree_up.py / scripts/worktree_down.py
- scripts/ui_run_playwright.mjs
- scripts/obs_up.sh / scripts/obs_down.sh / scripts/obs_query.py
- scripts/evidence_record.py
- scripts/pr_create.py / scripts/pr_sync_followups.py
- scripts/pr_merge.py
- scripts/ci_triage.py
- scripts/check_taste_invariants.py
- scripts/check_automerge_allowlist.py
- [scripts/budget_check.py](../../scripts/budget_check.py)

Observability stack config lives under `.harness/observability/` and is orchestrated via `scripts/obs_up.sh` / `scripts/obs_down.sh`.
