---
owner: developer-experience
last_verified: {{GENERATED_DATE}}
---

# Harness Skills Reference (FastAPI Enhanced)

When profile is `enhanced`, this template ships repo-embedded skills under `.agents/skills/`:

1. `knowledge-base-steward`
2. `architecture-and-taste-guards`
3. `worktree-dev-harness`
4. `ui-legibility-harness`
5. `observability-harness`
6. `evidence-recorder`
7. `pr-and-review-ops`
8. `ci-triage-and-recovery`
9. `entropy-gc-bot`
10. `merge-ops`

These expose the same skill names as the Next.js enhanced profile so agents can discover a consistent interface while keeping FastAPI-specific runtime defaults.

Capability boundary for this profile:

- Goal: full harness execution loops for FastAPI repositories (worktree, UI legibility, observability, evidence, and PR/CI ops).
- Worktree lifecycle:
  - `python3 scripts/worktree_up.py --task <task>` (default start command: `uv run uvicorn app.main:app --port {port} --reload`)
  - readiness probe defaults to `http://127.0.0.1:{port}/health`
  - state artifact: `.worktrees/<task>/state.json`
- UI legibility:
  - `node scripts/ui_run_playwright.mjs --scenario ui_scenarios/smoke.json --task <task> [--base-url <url>]`
  - default smoke scenario targets FastAPI docs (`/docs`)
  - artifacts under `.codex/artifacts/ui/<task>/`
- Observability:
  - `bash scripts/obs_up.sh --task <task>`
  - `python3 scripts/obs_query.py --task <task> --kind <logql|promql|traceql> --query <expr>`
  - `bash scripts/obs_down.sh --task <task>`
  - compose assets under `.harness/observability/` (`docker-compose.yml`, `prometheus.yml`, `tempo.yaml`, `otelcol-config.yaml`)
  - OTEL collector forwards `.worktrees/*/dev.log` to Loki; log queries can target `launching:` bootstrap lines
  - state/report paths:
    - `.codex/state/obs/<task>.json`
    - `.codex/artifacts/obs/<task-or-global>/<kind>-latest.json`
- Evidence packaging:
  - `python3 scripts/evidence_record.py --issue <slug> --before-ref <ref> --after-ref <ref>`
  - output root: `.codex/artifacts/evidence/<issue>/`
- PR/CI loop:
  - `python3 scripts/pr_create.py`
  - `python3 scripts/pr_sync_followups.py`
  - `python3 scripts/pr_merge.py`
  - `python3 scripts/ci_triage.py`
  - `python3 scripts/check_automerge_allowlist.py`
