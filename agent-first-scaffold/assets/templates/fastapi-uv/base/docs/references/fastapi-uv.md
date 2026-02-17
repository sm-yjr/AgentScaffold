---
owner: service-platform
last_verified: {{GENERATED_DATE}}
---

# FastAPI + uv Reference

Companion docs: [docs/design-docs/index.md](../design-docs/index.md), [docs/references/tooling.md](tooling.md)

## Baseline Commands

```bash
uv sync --frozen --dev
uv run uvicorn app.main:app --reload
uv run pytest
```

## Why this stack

- Stable service framework with typed contracts
- Fast feedback loops with uv and ruff
- Easy to encode mechanical checks
