# AGENTS.md

## Mission

Build and maintain `{{PROJECT_NAME}}` with an agent-first workflow.

## First Read Order

1. `AGENTS.md`
2. `ARCHITECTURE.md`
3. `docs/design-docs/index.md`
4. `docs/design-docs/core-beliefs.md`
5. `docs/product-specs/index.md`
6. `docs/exec-plans/tech-debt-tracker.md`
7. `docs/quality/gradecard.md`
8. `docs/RELIABILITY.md`
9. `docs/SECURITY.md`

## Operating Model

- Treat this file as a map, not a full manual.
- Keep durable knowledge in `docs/`.
- Prefer executable rules over prose-only rules.
- Encode repeatable quality checks in scripts and CI.
- Escalate only for product judgment or risk tradeoffs.

## System of Record

- `docs/` is the source of truth.
- If a decision affects architecture, update docs in the same change.
- If behavior and docs diverge, fix both before merge.

## Repository Map

- `ARCHITECTURE.md`: domain and layer model
- `docs/design-docs/index.md`: catalog of design docs
- `docs/design-docs/core-beliefs.md`: agent-first beliefs and invariants
- `docs/exec-plans/active/`: active execution plans
- `docs/exec-plans/completed/`: completed plans and decision logs
- `docs/exec-plans/tech-debt-tracker.md`: known debt and cleanup queue
- `docs/generated/db-schema.md`: generated schema references
- `docs/product-specs/index.md`: product behavior specs
- `docs/RELIABILITY.md`: SLOs, budgets, incident loop, and recovery policy
- `docs/SECURITY.md`: threat model, sensitive data handling, and dependency policy
- `docs/references/fastapi-uv.md`: stack guide and commands
- `docs/references/ci-and-lint.md`: CI and mechanical rules
- `docs/quality/gradecard.md`: quality grades by domain/layer

## Development Loop

1. Convert request into acceptance criteria.
2. Create or update plan artifacts in `docs/exec-plans/active/`.
3. Implement minimal change with clear boundaries.
4. Run local checks (`uv run ruff check .`, `uv run pytest`).
5. Run knowledge checks (`python3 scripts/validate_knowledge_base.py`).
6. Update docs/specs/gradecard when behavior changes.
7. Prefer short-lived PRs and fast correction loops.
8. For flaky or low-risk failures, land with a tracked follow-up instead of blocking indefinitely.

## Boundary Rules

- Respect layer direction: Types -> Config -> Repo -> Service -> Runtime -> API.
- Cross-cutting dependencies must enter through Providers interfaces.
- Parse untrusted input at boundaries.
- Keep shared invariants in central helpers.
- Prefer clear contracts over implicit coupling.

## CI Rules

- CI must run format, lint, tests, and knowledge validation.
- CI must run architecture boundary checks with remediation-first messages.
- CI must run layer dependency checks on code imports.
- Merge mode `strict` blocks on non-critical checks; `throughput` records follow-up tasks instead.
- Do not bypass knowledge checks for feature changes.
- Keep workflows fast and deterministic.

## Taste Invariants

- Structured logs only.
- Keep files small and composable.
- Name schema and type artifacts predictably.
- Keep changes legible to future agents.

## Enhanced Profile Modules

When `{{PROFILE}}` is `enhanced`, also use:

- `.agents/skills/` for repo-embedded harness skills
- `scripts/create_worktree.sh`
- `scripts/new_exec_plan.py`
- `scripts/close_exec_plan.py`
- `scripts/update_docs_index.py`
- `scripts/worktree_up.py` / `scripts/worktree_down.py`
- `scripts/ui_run_playwright.mjs`
- `scripts/obs_up.sh` / `scripts/obs_down.sh` / `scripts/obs_query.py`
- `scripts/evidence_record.py`
- `scripts/pr_create.py` / `scripts/pr_sync_followups.py`
- `scripts/ci_triage.py`
- `scripts/check_taste_invariants.py`
- `scripts/check_automerge_allowlist.py`
- `scripts/doc_gardening.py`
- `scripts/quality_grade_refresh.py`
- `.github/workflows/doc-gardening.yml`
- `.github/workflows/quality-grade-refresh.yml`

## Escalation

Escalate when:

- Product intent is ambiguous.
- Security/privacy risk is unclear.
- Tradeoff requires human judgment.

Do not escalate for routine implementation tasks.

## Done Checklist

- Service starts.
- Tests pass.
- Docs reflect behavior.
- Gradecard updated when quality changes.
- No orphan plans in active folder.
