# Template Contract

This contract is mandatory for every scaffold template in this skill.

## Required Inputs

- `template`: `nextjs-pnpm` or `fastapi-uv`
- `profile`: `base` or `enhanced`
- `target`: absolute path to empty directory (or git-only workspace with just `.git/`)
- `projectName`: display/runtime project name
- `mergeMode`: `strict` or `throughput`
  - default: `throughput`

## Required Generated Files

Every scaffold must include the following paths:

- `AGENTS.md`
- `ARCHITECTURE.md`
- `docs/architecture/layers.json`
- `docs/design-docs/index.md`
- `docs/design-docs/core-beliefs.md`
- `docs/exec-plans/active/.gitkeep`
- `docs/exec-plans/active/README.md`
- `docs/exec-plans/completed/.gitkeep`
- `docs/exec-plans/completed/README.md`
- `docs/exec-plans/tech-debt-tracker.md`
- `docs/generated/db-schema.md`
- `docs/product-specs/index.md`
- `docs/RELIABILITY.md`
- `docs/SECURITY.md`
- `docs/references/`
- `docs/quality/budgets.json`
- `docs/quality/gradecard.md`
- `.github/workflows/ci.yml`
- `scripts/budget_check.py`
- `scripts/validate_knowledge_base.py`
- `scripts/check_architecture_rules.py`
- `scripts/check_layer_dependencies.py`
- `scripts/check_ci_docs_sync.py`
- `scripts/run_non_critical_checks.py`

## Required Invariants

- `AGENTS.md` is map-style and line-bounded (target 80-130 lines)
- `docs/` is treated as system of record
- Mechanical validation exists both locally and in CI
- Fresh scaffold output includes an initial git commit when repository has no `HEAD`
- Plan artifacts preserve progress logs and decision logs in-repo
- Package manager is explicitly configured by template
- Application framework baseline is present by template
- Architecture boundary contract is checked mechanically with remediation messages
- CI workflow and docs command map stay synchronized via mechanical checks
- Merge strategy is explicit: strict blocking or throughput follow-up
- Key docs include freshness metadata (`owner`, `last_verified`) and pass staleness checks
- Reliability and security docs are first-class system-of-record entries and pass staleness checks
- Template copy skips transient bytecode artifacts (`__pycache__/`, `*.pyc`, `*.pyo`, `*.pyd`)

## Template-Specific Requirements

### nextjs-pnpm

- `package.json` with `packageManager` set to pnpm
- `pnpm-lock.yaml` is committed and used with frozen installs
- Enhanced profile lockfile must include the profile-specific dependency delta (for example `playwright@1.52.0`)
- TypeScript + Next.js app baseline files
- Formatting and linting configuration
- `docs/references/harness-skills.md` exists as map entry for embedded harness modules

### fastapi-uv

- `pyproject.toml` with FastAPI and uv-oriented workflow
- `uv.lock` is committed and used with frozen syncs
- `app/main.py` baseline service
- Ruff + pytest setup

## Enhanced Profile Requirements

When `profile=enhanced`, scaffold must include:

- `.github/workflows/doc-gardening.yml`
- `.github/workflows/quality-grade-refresh.yml`
- Worktree helper script (`scripts/create_worktree.sh`)
- Maintenance scripts for doc gardening and quality refresh

For `nextjs-pnpm` enhanced profile, scaffold must also include:

- Repo-embedded skills under `.agents/skills/*/SKILL.md`
- Harness scripts:
  - `scripts/new_exec_plan.py`, `scripts/close_exec_plan.py`, `scripts/update_docs_index.py`
  - `scripts/worktree_up.py`, `scripts/worktree_down.py`, `scripts/find_free_port.py`
  - `scripts/ui_run_playwright.mjs`
  - `scripts/obs_up.sh`, `scripts/obs_down.sh`, `scripts/obs_query.py`
  - `scripts/evidence_record.py`
  - `scripts/pr_create.py`, `scripts/pr_sync_followups.py`
  - `scripts/pr_merge.py`
  - `scripts/ci_triage.py`
  - `scripts/check_automerge_allowlist.py`
  - `scripts/check_taste_invariants.py`
- Observability harness config at `.harness/observability/docker-compose.yml`
- Tempo config at `.harness/observability/tempo.yaml`
- OpenTelemetry collector config at `.harness/observability/otelcol-config.yaml`
- OTEL collector logs pipeline must route `.worktrees/*/dev.log` into Loki
- Scenario fixtures under `ui_scenarios/`
- Artifact roots for deterministic outputs:
  - `.worktrees/<task>/state.json`
  - `.codex/artifacts/ui/<task>/...`
  - `.codex/artifacts/obs/<task-or-global>/<kind>-latest.json`
  - `.codex/state/obs/<task>.json`
  - `.codex/artifacts/evidence/<issue>/before_after.md`

For `fastapi-uv` enhanced profile, scaffold must include:

- Same embedded skill names as nextjs enhanced under `.agents/skills/*/SKILL.md`
- Harness scripts:
  - `scripts/new_exec_plan.py`, `scripts/close_exec_plan.py`, `scripts/update_docs_index.py`
  - `scripts/worktree_up.py`, `scripts/worktree_down.py`, `scripts/find_free_port.py`
  - `scripts/ui_run_playwright.mjs`
  - `scripts/obs_up.sh`, `scripts/obs_down.sh`, `scripts/obs_query.py`
  - `scripts/evidence_record.py`
  - `scripts/pr_create.py`, `scripts/pr_sync_followups.py`
  - `scripts/pr_merge.py`
  - `scripts/ci_triage.py`
  - `scripts/check_automerge_allowlist.py`
  - `scripts/check_taste_invariants.py`
- Observability harness config at `.harness/observability/docker-compose.yml`
- Tempo config at `.harness/observability/tempo.yaml`
- OpenTelemetry collector config at `.harness/observability/otelcol-config.yaml`
- OTEL collector logs pipeline must route `.worktrees/*/dev.log` into Loki
- Scenario fixtures under `ui_scenarios/`
- Artifact roots for deterministic outputs:
  - `.worktrees/<task>/state.json`
  - `.codex/artifacts/ui/<task>/...`
  - `.codex/artifacts/obs/<task-or-global>/<kind>-latest.json`
  - `.codex/state/obs/<task>.json`
  - `.codex/artifacts/evidence/<issue>/before_after.md`
