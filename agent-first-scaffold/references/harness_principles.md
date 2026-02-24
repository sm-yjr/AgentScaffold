# Harness Principles for Agent-First Scaffolds

This reference translates the harness engineering article into enforceable scaffold rules.

## 1) Start from empty, generate the first commit

Principle:

- Initialize from an empty repository
  - Allow git-only workspaces (`.git/` only) to support clone-first flows
- Generate the first scaffold from templates with Codex

Enforcement:

- `init_scaffold.py` rejects non-empty targets except git-only workspaces (exit code `2`)
- `init_scaffold.py` creates an initial commit (`chore: initial scaffold`) when repository has no `HEAD`

## 2) Keep AGENTS.md short and map-like

Principle:

- `AGENTS.md` is a table of contents, not an encyclopedia
- Keep the file around 100 lines and point to deeper docs

Enforcement:

- `validate_scaffold.py` enforces line count range (`80-130`)
- `validate_scaffold.py` enforces link coverage to key docs
- Template `AGENTS.md` explicitly states map-not-manual guidance

## 3) Treat repository docs as system of record

Principle:

- Structured `docs/` hierarchy stores design, plans, specs, references, quality data
- Keep this in version control and cross-linked

Enforcement:

- Required docs tree checks in `validate_scaffold.py`
- Repo-local `scripts/validate_knowledge_base.py` runs in CI
- Active/completed plan READMEs enforce progress log and decision log capture
- Reliability and security are explicit first-class docs (`docs/RELIABILITY.md`, `docs/SECURITY.md`) with freshness metadata
- Enhanced profile includes docs stewardship scripts (`new_exec_plan.py`, `close_exec_plan.py`, `update_docs_index.py`)

## 4) Encode constraints mechanically, not socially

Principle:

- Rules should be executable and checked automatically

Enforcement:

- CI workflows include lints/tests and knowledge-base validation
- Architecture boundary lint (`scripts/check_architecture_rules.py`) runs locally and in CI
- Layer dependency lint (`scripts/check_layer_dependencies.py`) reads `docs/architecture/layers.json` and validates actual code imports
- CI/docs sync lint (`scripts/check_ci_docs_sync.py`) prevents docs and workflow drift
- Enhanced profile adds taste invariants (`scripts/check_taste_invariants.py`) and repo-embedded skill contracts

## 5) Keep a small template set and predictable structure

Principle:

- Use a small number of templates for high reuse and legibility
- Prefer stable, inspectable structures

Enforcement:

- Two opinionated templates: `nextjs-pnpm`, `fastapi-uv`
- Shared directory contract and shared invariant checks

## 6) Continuous cleanup and quality feedback loops

Principle:

- Quality and consistency drift over time unless cleaned continuously
- High throughput requires short-lived PRs and cheap follow-up corrections

Enforcement:

- Enhanced profile includes:
  - `doc-gardening` workflow
  - `quality-grade-refresh` workflow
  - worktree helper script for isolated task loops
  - merge-mode aware non-critical checks with follow-up artifact generation and CI-visible summaries/artifacts
  - throughput-first default merge behavior with explicit strict override
  - auto-PR cleanup with low-risk automerge gated by `scripts/check_automerge_allowlist.py`
  - deterministic merge gate script (`scripts/pr_merge.py`) wired to review actions, CI checks, and allowlist policies
  - doc-gardening scan-before-write flow to avoid no-op maintenance PR churn

## 7) Improve agent legibility across execution surfaces

Principle:

- UI, logs, metrics, and traces should be directly legible to agents

Enforcement:

- Enhanced profiles ship worktree/runtime harness scripts (`nextjs-pnpm` and `fastapi-uv`)
- UI evidence generation (`scripts/ui_run_playwright.mjs`)
- Task-scoped observability helpers (`scripts/obs_up.sh --task`, `scripts/obs_query.py --task`)
- OTEL collector filelog pipeline routes `.worktrees/*/dev.log` to Loki for LogQL-readable runtime logs
- Evidence packaging (`scripts/evidence_record.py`)

## 8) Turn performance targets into executable budget gates

Principle:

- Startup and journey latency targets should be checked by scripts, not only documented.

Enforcement:

- Budget definitions in `docs/quality/budgets.json`
- Mechanical checker `scripts/budget_check.py` writes reports and follow-up artifacts
- `scripts/run_non_critical_checks.py` executes budgets in strict/throughput merge modes
