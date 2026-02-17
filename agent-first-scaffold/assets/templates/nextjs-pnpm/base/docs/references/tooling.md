---
owner: developer-experience
last_verified: {{GENERATED_DATE}}
---

# Tooling Reference

Related docs: [ARCHITECTURE.md](../../ARCHITECTURE.md), [docs/references/ci-and-lint.md](ci-and-lint.md), [docs/references/harness-skills.md](harness-skills.md)

Core tools:

- Next.js
- TypeScript
- pnpm
- ESLint
- Prettier
- Vitest

Enhanced profile harness tools:

- Playwright-based UI evidence runner (`scripts/ui_run_playwright.mjs`)
- Worktree lifecycle scripts (`scripts/worktree_up.py`, `scripts/worktree_down.py`)
- Observability helpers (`scripts/obs_up.sh --task <task>`, `scripts/obs_down.sh --task <task>`, `scripts/obs_query.py --task <task>`)
- PR/CI automation scripts (`scripts/pr_create.py`, `scripts/pr_sync_followups.py`, `scripts/ci_triage.py`)
