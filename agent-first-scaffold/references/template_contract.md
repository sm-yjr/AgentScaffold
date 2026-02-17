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
- `docs/design-docs/index.md`
- `docs/design-docs/core-beliefs.md`
- `docs/architecture/layers.json`
- `docs/exec-plans/active/.gitkeep`
- `docs/exec-plans/active/README.md`
- `docs/exec-plans/completed/.gitkeep`
- `docs/exec-plans/completed/README.md`
- `docs/exec-plans/tech-debt-tracker.md`
- `docs/generated/db-schema.md`
- `docs/product-specs/index.md`
- `docs/references/`
- `docs/quality/gradecard.md`
- `.github/workflows/ci.yml`
- `scripts/validate_knowledge_base.py`
- `scripts/check_architecture_rules.py`
- `scripts/check_layer_dependencies.py`
- `scripts/check_ci_docs_sync.py`
- `scripts/run_non_critical_checks.py`

## Required Invariants

- `AGENTS.md` is map-style and line-bounded (target 80-130 lines)
- `docs/` is treated as system of record
- Mechanical validation exists both locally and in CI
- Plan artifacts preserve progress logs and decision logs in-repo
- Package manager is explicitly configured by template
- Application framework baseline is present by template
- Architecture boundary contract is checked mechanically with remediation messages
- CI workflow and docs command map stay synchronized via mechanical checks
- Merge strategy is explicit: strict blocking or throughput follow-up
- Key docs include freshness metadata (`owner`, `last_verified`) and pass staleness checks
- Template copy skips transient bytecode artifacts (`__pycache__/`, `*.pyc`, `*.pyo`, `*.pyd`)

## Template-Specific Requirements

### nextjs-pnpm

- `package.json` with `packageManager` set to pnpm
- `pnpm-lock.yaml` is committed and used with frozen installs
- TypeScript + Next.js app baseline files
- Formatting and linting configuration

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
