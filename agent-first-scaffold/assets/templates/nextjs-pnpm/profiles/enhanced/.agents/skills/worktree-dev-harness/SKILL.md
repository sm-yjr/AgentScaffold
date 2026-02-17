---
name: worktree-dev-harness
description: Create isolated git worktrees with dedicated ports and lifecycle state for per-task execution loops.
---

# Worktree Dev Harness

## Overview
Run one isolated app instance per task.

## Workflow
1. `python3 scripts/worktree_up.py --task <task> --base <ref>`
2. Read `.worktrees/<task>/state.json` for path/port/log/pid/boot_ms/base_ref.
3. `python3 scripts/worktree_down.py --task <task> [--remove-worktree]`

## Output Contract
- `.worktrees/<task>/state.json`
- `.worktrees/<task>/dev.log`

## Validation
- `python3 scripts/worktree_up.py --help`
- `python3 scripts/worktree_down.py --help`
