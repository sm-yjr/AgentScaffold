---
name: knowledge-base-steward
description: Maintain docs as system of record by creating and updating execution plans, design/spec indexes, and metadata with machine-verifiable checks.
---

# Knowledge Base Steward

## Overview
Create or update docs artifacts that agents rely on for progressive disclosure.

## Preconditions
- Python 3.12+
- Repo has `docs/` tree from scaffold

## Workflow
1. Generate an execution plan with `python3 scripts/new_exec_plan.py --title <title> [--issue <url>] [--pr <url>]`.
2. Update docs indexes using `python3 scripts/update_docs_index.py`.
3. Close completed plans with `python3 scripts/close_exec_plan.py`.
4. Validate with `python3 scripts/validate_knowledge_base.py`.

## Output Contract
- Plan files under `docs/exec-plans/active/` or `docs/exec-plans/completed/`
- Updated docs indexes
- Optional machine report via `--report`

## Validation
`python3 scripts/validate_knowledge_base.py`

## Failure Modes
- Missing docs tree
- Invalid slug/path

## Escalation
Escalate only when product intent conflicts across existing docs.
