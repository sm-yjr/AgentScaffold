---
owner: developer-experience
last_verified: {{GENERATED_DATE}}
---

# Harness Skills Reference (FastAPI Enhanced)

When profile is enhanced, this template ships repo-embedded compatibility skills under .agents/skills/:

1. knowledge-base-steward
2. architecture-and-taste-guards
3. worktree-dev-harness
4. ui-legibility-harness
5. observability-harness
6. evidence-recorder
7. pr-and-review-ops
8. ci-triage-and-recovery
9. entropy-gc-bot

These expose the same skill names as the Next.js enhanced profile so agents can discover a consistent interface. Some scripts are compatibility stubs and emit status=not_implemented with remediation guidance.

Capability boundary for this profile:

- Goal: interface parity and discoverability, not feature parity.
- Python harness entrypoints return a structured compatibility payload with:
  - `tool`, `status`, `message`, `capability_level`, `profile`, `remediation`, `next_steps`
- Bash/Node stubs keep the same `status=not_implemented` contract and remediation path.
- When a task requires full worktree/UI/observability automation, switch to `nextjs-pnpm` enhanced or implement project-specific adapters behind the same CLI entrypoints.
