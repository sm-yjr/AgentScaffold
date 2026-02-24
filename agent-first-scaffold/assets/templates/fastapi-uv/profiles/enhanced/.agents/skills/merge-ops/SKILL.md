---
name: merge-ops
description: Apply deterministic merge gates using review actions, CI state, allowlist, and optional evidence checks.
---

# Merge Ops

## Workflow
1. Refresh review actions:
   `python3 scripts/pr_sync_followups.py --review-actions-output .codex/followups/review_actions.json`
2. Dry-run merge readiness:
   `python3 scripts/pr_merge.py --pr <pr-number-or-url> --report .codex/reports/pr-merge.json`
3. Execute merge only when `merge_ready=true`:
   `python3 scripts/pr_merge.py --pr <pr-number-or-url> --require-evidence --evidence-report .codex/artifacts/evidence/<issue>/report.json --execute --report .codex/reports/pr-merge.json`

## Output Contract
- `.codex/reports/pr-merge.json`: deterministic merge decision report
- `.codex/reports/automerge-allowlist.json`: allowlist gate evidence
- return code `0`: merge-ready (and merged if `--execute`)
- return code `1`: merge blocked or merge execution failed with remediation instructions
