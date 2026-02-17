---
name: pr-and-review-ops
description: Generate structured PR content, sync follow-up artifacts, and standardize review loops.
---

# PR and Review Ops

## Workflow
1. `python3 scripts/pr_create.py --title <title> --output .codex/reports/pr-body.md`
2. `python3 scripts/pr_sync_followups.py --output .codex/reports/pr-followups.md --review-output .codex/followups/review.md`
3. Use `gh pr create` or `gh pr edit` with generated content.
