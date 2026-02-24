---
name: observability-harness
description: Manage ephemeral observability stack and query logs/metrics/traces with structured output.
---

# Observability Harness

## Workflow
1. `bash scripts/obs_up.sh --task <task>`
2. Query with `python3 scripts/obs_query.py --task <task> --kind <logql|promql|traceql> --query <expr>`
3. `bash scripts/obs_down.sh --task <task>`

`obs_up` starts Prometheus/Loki/Grafana/Tempo plus an OpenTelemetry Collector:
- OTLP gRPC ingress at `ports.otlp_grpc`
- Prometheus-exported OTLP metrics at `ports.otel_metrics`
- Collector telemetry scraped by Prometheus for stable baseline signals (`up`, `otelcol_*`)
- Filelog-to-Loki pipeline for worktree logs (`.worktrees/*/dev.log`)

Example log query:
- `python3 scripts/obs_query.py --task <task> --kind logql --query '{filename=~".*dev\\.log"} |= "launching:"'`

## Output Contract
- Query report JSON defaults to `.codex/artifacts/obs/<task-or-global>/<kind>-latest.json`
- Use `--report stdout` for terminal-only output, or `--report <path>` to override file output
- Task state stored under `.codex/state/obs/<task>.json`
