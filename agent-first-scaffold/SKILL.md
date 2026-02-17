---
name: agent-first-scaffold
description: Generate an agent-first scaffold from an empty repository (workspace may contain only `.git/`) using a small template set (nextjs-pnpm or fastapi-uv). Use when asked to bootstrap/init a new project, create repository structure, CI configuration, formatting rules, package manager setup, application framework, and initial AGENTS.md plus docs/ knowledge base. Trigger on requests like "bootstrap repo", "create scaffold", "set up CI/lint/formatter/package manager/framework", "初始化脚手架", "从零搭项目", or "生成 AGENTS.md 模板".
---

# Agent-First Scaffold

## Overview

Use this skill to initialize a new repository with an agent-first scaffold aligned to the harness engineering principles:

- Start from an empty repository (or git-only workspace)
- Generate with a small template set
- Keep `AGENTS.md` short and map-like
- Treat `docs/` as system of record
- Enforce rules mechanically in CI and validation scripts
- Keep plans and decisions repo-local for progressive disclosure

## Workflow

### Step 1: Choose the scaffold profile

Select one template:

- `nextjs-pnpm`: TypeScript web app baseline (Next.js + pnpm)
- `fastapi-uv`: Python service baseline (FastAPI + uv)

Select one profile:

- `base`: Core scaffold only
- `enhanced`: Core scaffold plus worktree helpers, doc-gardening, and quality-grade refresh workflows

### Step 2: Initialize the scaffold

Run:

```bash
python3 scripts/init_scaffold.py \
  --template <nextjs-pnpm|fastapi-uv> \
  --profile <base|enhanced> \
  --target <absolute_path> \
  --project-name <name> \
  [--merge-mode <strict|throughput>]
```

What the initializer guarantees:

- Enforces empty target directory or git-only workspace (`.git/` only)
- Materializes template files
- Writes `scaffold.config.json`
- Runs structural self-validation
- Seeds architecture boundary lint and knowledge-base lint hooks
- Seeds layer dependency lint and merge-mode aware non-critical checks

### Step 3: Validate or debug directly

Run:

```bash
python3 scripts/validate_scaffold.py --target <absolute_path> --report stdout
```

Use `--report /absolute/path/report.json` to save machine-readable diagnostics.

### Step 4: Run skill self-checks

Run:

```bash
bash scripts/run_self_check.sh
```

This covers positive and negative scenarios (including required failure cases).

## Output Contract

Each scaffold must include:

- Repository structure
- CI configuration
- Formatting rules
- Package manager setup
- Application framework
- Initial `AGENTS.md`
- `docs/` knowledge base structure
- Mechanical validation hooks (CI + local scripts)
- Architecture boundary checks with remediation-first error messages
- Configurable merge strategy: `strict` or `throughput`
- Default merge strategy favors throughput (`throughput`) unless strict blocking is explicitly requested
- For `nextjs-pnpm` + `enhanced`, repo-embedded harness skills and execution scripts for worktrees, UI evidence, observability, PR ops, CI triage, and entropy GC loops

Detailed contract: `references/template_contract.md`

## References

Read these as needed:

- `references/harness_principles.md`: source principles mapped to checks
- `references/template_contract.md`: required files and invariants
- `references/ci_and_lint_rules.md`: CI/lint expectations by template
