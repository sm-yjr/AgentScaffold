# CI and Lint Rules

This file documents the mechanical rules expected in generated scaffolds.

## Shared Rules

All templates must run these categories in CI:

- Formatting check
- Lint/static check
- Tests
- Knowledge-base structure check (`scripts/validate_knowledge_base.py`)
- Architecture boundary check (`scripts/check_architecture_rules.py`)
- Layer dependency check (`scripts/check_layer_dependencies.py`)
- CI/docs sync check (`scripts/check_ci_docs_sync.py`)
- Merge-mode aware non-critical check runner (`scripts/run_non_critical_checks.py`)

All templates must include a local aggregated `check` command.
Architecture lint errors should include remediation guidance so agents can self-correct quickly.

Merge mode policy:

- `strict`: non-critical checks failing will block the run
- `throughput`: non-critical checks failing produce follow-up artifacts instead of blocking
- Default profile policy should prefer `throughput` for high-velocity loops
- Throughput follow-up artifacts must be visible in CI summaries and uploaded artifacts
- Taste invariants are severity-scoped:
  - `hard`: blocking in CI
  - `soft`: recorded by non-critical checks and follow-up artifacts in throughput mode

## nextjs-pnpm

Required baseline:

- Node 22 in CI
- Python 3.12 setup in CI (for mechanical lint scripts)
- pnpm setup
- Commands:
  - `pnpm install --frozen-lockfile`
  - `pnpm check`
  - `python3 scripts/validate_knowledge_base.py`
  - `python3 scripts/check_architecture_rules.py`
  - `python3 scripts/check_layer_dependencies.py`
  - `python3 scripts/check_ci_docs_sync.py`
  - `python3 scripts/run_non_critical_checks.py`

Expected config files:

- `.prettierrc.json`
- `.eslintrc.json`
- `tsconfig.json`

## fastapi-uv

Required baseline:

- Python 3.12 in CI
- uv setup
- Commands:
  - `uv sync --frozen --dev`
  - `uv run ruff check .`
  - `uv run ruff format --check .`
  - `uv run pytest`
  - `python3 scripts/validate_knowledge_base.py`

Expected config files:

- `pyproject.toml` with ruff + pytest sections

## Enhanced Profile Jobs

Enhanced profile adds recurring maintenance jobs:

- `doc-gardening`: detect stale docs and TODO drift; in nextjs enhanced it can run in write mode and open PRs.
- `quality-grade-refresh`: refresh quality gradecard metadata and open PRs.

Enhanced closure requirements:

- `quality-grade-refresh` writes updates and can auto-open a PR.
- `doc-gardening` publishes JSON report artifacts and can open fix-up PRs.
- `doc-gardening` must scan first and run write mode only when findings exist.
- Both jobs must install Python explicitly and emit machine-readable reports.
- Low-risk automerge is allowed only when `scripts/check_automerge_allowlist.py` passes.
- `doc-gardening` repairs must be semantic (real markdown links), not token-only text injection.
