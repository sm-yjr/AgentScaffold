---
owner: architecture
last_verified: {{GENERATED_DATE}}
---

# Golden Principles

These rules are intentionally mechanical so agents can self-correct quickly.

1. Prefer shared utility packages over one-off helpers.
2. Validate boundaries with typed SDKs instead of probing unknown shapes.
3. Keep cross-cutting behavior behind Providers interfaces.
4. Keep files small and composable when adding new logic.
5. Use structured logs instead of ad-hoc console logging.
6. Keep evidence in repo artifacts whenever a fix relies on behavior verification.
