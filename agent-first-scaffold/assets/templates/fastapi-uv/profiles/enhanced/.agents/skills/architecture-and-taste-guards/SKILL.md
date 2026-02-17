---
name: architecture-and-taste-guards
description: FastAPI enhanced compatibility skill. This profile exposes the same interface as nextjs enhanced, with script stubs where full implementation is not available.
---

# architecture-and-taste-guards

## Workflow
1. Run the matching script entrypoint under scripts/.
2. Read structured JSON output.
3. If status is not_implemented, follow the remediation guidance and continue with manual or next-best automation.

## Output Contract
- JSON payload with: tool, status, message, remediation, capability_level, profile, next_steps.
