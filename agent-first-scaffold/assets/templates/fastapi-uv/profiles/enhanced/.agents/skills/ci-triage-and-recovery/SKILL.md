---
name: ci-triage-and-recovery
description: Classify CI failures and output reproducible local commands and remediation guidance.
---

# CI Triage and Recovery

## Workflow
1. `python3 scripts/ci_triage.py --run-id <id>` or `--log-file <path>`
2. Inspect `.codex/reports/ci-triage.json`
3. Inspect `.codex/followups/ci.md` and execute suggested actions.
4. Optional: `--rerun-failed` to retry failed CI jobs.
