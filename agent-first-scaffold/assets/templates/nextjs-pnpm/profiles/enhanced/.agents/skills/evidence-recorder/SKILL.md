---
name: evidence-recorder
description: Produce before/after evidence packages for bug reproduction and verification.
---

# Evidence Recorder

## Workflow
1. `python3 scripts/evidence_record.py --issue <slug>`
2. Review outputs under `.codex/artifacts/evidence/<slug>/`

## Output Contract
- failure and success UI artifacts
- `before_after.md` summary
