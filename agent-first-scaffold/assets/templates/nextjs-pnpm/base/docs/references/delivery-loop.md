---
owner: developer-experience
last_verified: {{GENERATED_DATE}}
---

# Delivery Loop Playbook

Related docs: [AGENTS.md](../../AGENTS.md), [docs/references/ci-and-lint.md](ci-and-lint.md), [docs/references/harness-skills.md](harness-skills.md)

## Profile Scope

- This playbook is fully executable when profile is `enhanced`.
- In `base`, keep the same loop intent but substitute unavailable enhanced scripts with manual equivalents.

## Ralph Wiggum Loop

Use this iteration loop until a PR is merge-ready:

1. Self-review and gather evidence.
2. Request review (human or agent) and sync feedback.
3. Apply fixes and rerun proof.
4. Repeat until loop stop conditions are met.

Repo skills to pull context quickly:

- `knowledge-base-steward`
- `worktree-dev-harness`
- `ui-legibility-harness`
- `evidence-recorder`
- `pr-and-review-ops`
- `ci-triage-and-recovery`

## Executable Steps

### 1) Create plan and docs anchors

Commands:

```bash
python3 scripts/new_exec_plan.py --title "<change title>" --issue "<issue-or-link>"
python3 scripts/update_docs_index.py --doc-type design --file docs/design-docs/<doc>.md
python3 scripts/update_docs_index.py --doc-type product --file docs/product-specs/<spec>.md
```

Artifacts:

- `docs/exec-plans/active/<slug>/README.md`
- `docs/exec-plans/tech-debt-tracker.md` (row appended when missing)
- Updated docs index entries for new design/spec documents

Stop condition:

- The active plan exists and is actively updated.
- Any new design/spec file is discoverable from an index doc.

### 2) Start isolated task environment

Commands:

```bash
python3 scripts/worktree_up.py --task <task> --base HEAD
cat .worktrees/<task>/state.json
```

Artifacts:

- `.worktrees/<task>/state.json`
- `.worktrees/<task>/dev.log`

Stop condition:

- `state.json` includes a reachable `ready_url`, plus `pid` and `port`.

### 3) Self-review and produce proof

Commands:

```bash
pnpm check
python3 scripts/validate_knowledge_base.py
python3 scripts/run_non_critical_checks.py --report .codex/reports/noncritical-checks.json
python3 scripts/budget_check.py --task <task> --mode {{MERGE_MODE}} --report .codex/reports/budgets.json
node scripts/ui_run_playwright.mjs --scenario ui_scenarios/smoke.json --task <task> --base-url <ready_url>
python3 scripts/evidence_record.py --issue <issue-slug> --before-ref origin/main --after-ref HEAD
```

Artifacts:

- `.codex/reports/noncritical-checks.json`
- `.codex/reports/budgets.json`
- `.codex/followups/noncritical-checks.md` (written when throughput mode records non-critical failures)
- `.codex/followups/budgets.md` (written when throughput mode records budget violations)
- `.codex/artifacts/ui/<task>/report.json` and UI artifacts
- `.codex/artifacts/evidence/<issue-slug>/before_after.md`
- `.codex/artifacts/evidence/<issue-slug>/report.json`

Stop condition:

- Blocking checks are green.
- If evidence capture is required, `overall_ok` in evidence report is `true`.
- Deferred non-critical work is tracked in `.codex/followups/noncritical-checks.md`.

### 4) Open or refresh PR package

Commands:

```bash
python3 scripts/pr_create.py \
  --title "<PR title>" \
  --plan docs/exec-plans/active/<slug>/README.md \
  --artifacts ".codex/artifacts/ui/<task>/report.json, .codex/artifacts/evidence/<issue-slug>/before_after.md" \
  --output .codex/reports/pr-body.md

python3 scripts/pr_sync_followups.py \
  --output .codex/reports/pr-followups.md \
  --review-output .codex/followups/review.md \
  --review-actions-output .codex/followups/review_actions.json
```

Then publish or refresh via GitHub CLI:

```bash
gh pr create --title "<PR title>" --body-file .codex/reports/pr-body.md
# or for an existing PR:
gh pr edit --body-file .codex/reports/pr-body.md
```

Artifacts:

- `.codex/reports/pr-body.md`
- `.codex/reports/pr-followups.md`
- `.codex/followups/review.md`
- `.codex/followups/review_actions.json`

Stop condition:

- PR is open (or updated) and follow-up artifacts match the latest state.

### 5) Process feedback and CI, then iterate

Commands:

```bash
python3 scripts/pr_sync_followups.py \
  --output .codex/reports/pr-followups.md \
  --review-output .codex/followups/review.md \
  --review-actions-output .codex/followups/review_actions.json

python3 scripts/ci_triage.py --run-id <gh-run-id> --report .codex/reports/ci-triage.json --followup .codex/followups/ci.md
# optional flake retry:
python3 scripts/ci_triage.py --run-id <gh-run-id> --rerun-failed --report .codex/reports/ci-triage.json --followup .codex/followups/ci.md
```

Artifacts:

- `.codex/reports/ci-triage.json`
- `.codex/followups/ci.md`
- Refreshed `.codex/followups/review_actions.json`

Stop condition:

- `review_actions.json` has no blocking review items, no failing checks, and no open questions.
- CI follow-ups are resolved or intentionally tracked.
- If any condition fails, return to Step 3.

### 6) Merge with safety gates

Commands:

```bash
python3 scripts/pr_merge.py --pr <pr-number-or-url> --report .codex/reports/pr-merge.json
python3 scripts/pr_merge.py --pr <pr-number-or-url> --require-evidence --evidence-report .codex/artifacts/evidence/<issue-slug>/report.json --execute --report .codex/reports/pr-merge.json
```

Artifacts:

- `.codex/reports/pr-merge.json`
- `.codex/reports/automerge-allowlist.json`

Stop condition:

- `pr_merge` reports `merge_ready=true`.
- Merge is executed only after deterministic gates pass.

### 7) Close execution plan and clean up

Commands:

```bash
python3 scripts/close_exec_plan.py --slug <slug> --note "merged in PR #<number>"
python3 scripts/worktree_down.py --task <task> --remove-worktree
```

Artifacts:

- `docs/exec-plans/completed/<slug>.md`
- Worktree state cleaned under `.worktrees/<task>/`

Stop condition:

- No orphan active plan remains for this change.
- Worktree process is stopped and task state is cleaned.

## Shortest Closed-Loop Example

```bash
python3 scripts/new_exec_plan.py --title "Fix signup validation" --issue "https://github.com/acme/app/issues/123"
python3 scripts/worktree_up.py --task issue-123 --base HEAD
READY_URL="$(cat .worktrees/issue-123/state.json | python3 -c 'import json,sys; print(json.load(sys.stdin)[\"ready_url\"])')"
python3 scripts/run_non_critical_checks.py --report .codex/reports/noncritical-checks.json
node scripts/ui_run_playwright.mjs --scenario ui_scenarios/smoke.json --task issue-123 --base-url "$READY_URL"
python3 scripts/evidence_record.py --issue issue-123 --before-ref origin/main --after-ref HEAD
python3 scripts/pr_create.py --title "fix: signup validation" --plan docs/exec-plans/active/fix-signup-validation/README.md --artifacts ".codex/artifacts/evidence/issue-123/before_after.md" --output .codex/reports/pr-body.md
gh pr create --title "fix: signup validation" --body-file .codex/reports/pr-body.md
python3 scripts/pr_sync_followups.py --output .codex/reports/pr-followups.md --review-output .codex/followups/review.md --review-actions-output .codex/followups/review_actions.json
python3 scripts/ci_triage.py --run-id <run-id> --report .codex/reports/ci-triage.json --followup .codex/followups/ci.md
python3 scripts/pr_merge.py --pr <pr-number-or-url> --require-evidence --evidence-report .codex/artifacts/evidence/issue-123/report.json --execute --report .codex/reports/pr-merge.json
python3 scripts/close_exec_plan.py --slug fix-signup-validation --note "merged in PR #456"
python3 scripts/worktree_down.py --task issue-123 --remove-worktree
```
