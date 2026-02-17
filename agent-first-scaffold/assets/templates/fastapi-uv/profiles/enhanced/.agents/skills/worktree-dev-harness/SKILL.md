---
name: worktree-dev-harness
description: Create isolated git worktrees with dedicated ports and lifecycle state for per-task execution loops.
---

# Worktree Dev Harness

## Overview
Run one isolated app instance per task.

## Workflow
1. `python3 scripts/worktree_up.py --task <task> --base <ref> [--with-obs|--obs-task <obs-task>]`
2. Read `.worktrees/<task>/state.json` for path/port/log/pid/boot_ms/base_ref (and `obs.*` when enabled).
3. `python3 scripts/worktree_down.py --task <task> [--remove-worktree]`

## Output Contract
- `.worktrees/<task>/state.json`
- `.worktrees/<task>/dev.log`
- When observability is enabled, dev server env includes `OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:<otlp_grpc_port>`.

## Validation
- `python3 scripts/worktree_up.py --help`
- `python3 scripts/worktree_down.py --help`
