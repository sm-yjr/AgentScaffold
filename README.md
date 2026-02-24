# Codex Best Practice

Skill-first repository for building **agent-first** projects with Codex.

## Core Skill

- Name: `agent-first-scaffold`
- Entry: [`agent-first-scaffold/SKILL.md`](agent-first-scaffold/SKILL.md)
- Purpose: bootstrap a new repo from empty to runnable, with architecture rules and docs-as-source-of-record built in.

## Why This Repo

- Scaffold a project from an empty repo (supports git-only workspace)
- Generate `AGENTS.md`, `ARCHITECTURE.md`, and structured `docs/`
- Add CI, lint, architecture boundaries, and validation scripts
- Choose template by stack, not by ad-hoc copy/paste

## Quick Start

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd codex-best-practice/agent-first-scaffold
```

Generate a project:

```bash
python3 scripts/init_scaffold.py \
  --template nextjs-pnpm \
  --profile base \
  --target /absolute/path/my-project \
  --project-name my-project
```

Validate the output:

```bash
python3 scripts/validate_scaffold.py --target /absolute/path/my-project --report stdout
```

## Templates

| Template | Stack | Package manager | Best for |
|---|---|---|---|
| `nextjs-pnpm` | Next.js + TypeScript | `pnpm` | Web app |
| `fastapi-uv` | FastAPI + Python | `uv` | API service |

## Profiles

| Profile | Includes |
|---|---|
| `base` | Core scaffold only |
| `enhanced` | Core scaffold + worktree helpers + doc-gardening/quality workflows |

## What You Get

- Map-style `AGENTS.md` for progressive disclosure
- `docs/` as system of record
- Mechanical checks in local scripts and CI
- Merge strategy support: `strict` or `throughput`

## Repository Layout

- `agent-first-scaffold/SKILL.md`: skill definition and workflow
- `agent-first-scaffold/assets/templates/`: scaffold templates
- `agent-first-scaffold/scripts/`: init, validation, and self-check scripts
- `agent-first-scaffold/references/`: contract and principles
- Root `*.md`: background notes and translated references for Codex practices

## Background Reading

- `harness-engineering.md`
- `beyond-rate-limits.md`
- `unrolling-the-codex-agent-loop.zh-Hans-CN.md`
- `codex-cli-agent-config.md`

## Notes

- This repository is centered on reusable skill workflow, not a standalone app.
- Before open-source release, add `LICENSE`, `CONTRIBUTING.md`, and `.gitignore` as needed.
