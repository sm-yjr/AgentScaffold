---
name: evidence-recorder
description: Produce before/after evidence packages for bug reproduction and verification.
---

# Evidence Recorder

## Workflow
1. `python3 scripts/evidence_record.py --issue <slug> --before-ref <ref> --after-ref <ref>`
2. Review outputs under `.codex/artifacts/evidence/<slug>/`

## Output Contract
- before and after UI artifacts
- `before_after.md` summary
- `report.json` with stage context (`ref`, `commit`, `port`, commands, outcomes)
