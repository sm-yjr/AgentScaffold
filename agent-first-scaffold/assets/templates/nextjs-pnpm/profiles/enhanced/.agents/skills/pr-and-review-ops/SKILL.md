---
name: pr-and-review-ops
description: Generate structured PR content, sync follow-up artifacts, and standardize review loops.
---

# PR and Review Ops

## Workflow
1. Build the PR body with proof links:
   `python3 scripts/pr_create.py --title <title> --plan <plan-path> --artifacts <artifact-list> --output .codex/reports/pr-body.md`
2. Publish or refresh PR context:
   `gh pr create --title <title> --body-file .codex/reports/pr-body.md` (or `gh pr edit --body-file ...`).
3. Sync review + follow-up artifacts:
   `python3 scripts/pr_sync_followups.py --output .codex/reports/pr-followups.md --review-output .codex/followups/review.md --review-actions-output .codex/followups/review_actions.json`
4. If checks fail, triage CI:
   `python3 scripts/ci_triage.py --run-id <id> --report .codex/reports/ci-triage.json --followup .codex/followups/ci.md`
5. Apply fixes, rerun local proof (`pnpm check`, `python3 scripts/run_non_critical_checks.py --report .codex/reports/noncritical-checks.json`), then repeat steps 3-4 until merge-ready.
6. Gate and merge mechanically:
   `python3 scripts/pr_merge.py --pr <pr-number-or-url> --report .codex/reports/pr-merge.json`
7. Execute merge when gates are green:
   `python3 scripts/pr_merge.py --pr <pr-number-or-url> --require-evidence --evidence-report .codex/artifacts/evidence/<issue>/report.json --execute --report .codex/reports/pr-merge.json`

Reference loop: `docs/references/delivery-loop.md`

## Output Contract
- `.codex/reports/pr-body.md`: PR body template with plan/artifact pointers
- `.codex/reports/pr-followups.md`: merged follow-up digest
- `.codex/followups/review.md`: human-readable review summary
- `.codex/followups/review_actions.json`: structured blocking/suggestion/question/check actions for iteration loops
- `.codex/reports/ci-triage.json`: CI failure classification when triage is run
- `.codex/reports/pr-merge.json`: merge decision/execute report
