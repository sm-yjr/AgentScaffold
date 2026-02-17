---
name: observability-harness
description: Manage ephemeral observability stack and query logs/metrics/traces with structured output.
---

# Observability Harness

## Workflow
1. `bash scripts/obs_up.sh`
2. Query with `python3 scripts/obs_query.py --kind <logql|promql|traceql> --query <expr>`
3. `bash scripts/obs_down.sh`

## Output Contract
- Query report JSON under `.codex/artifacts/obs/`
