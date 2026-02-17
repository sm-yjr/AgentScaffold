# {{PROJECT_NAME}}

Agent-first scaffold generated from template `{{TEMPLATE_ID}}` (`{{PROFILE}}`).

## Quick Start

```bash
uv sync --frozen --dev
uv run pytest
```

## Key Files

- `AGENTS.md`
- `ARCHITECTURE.md`
- `docs/`
- `.github/workflows/ci.yml`

## Commands

- `uv run uvicorn app.main:app --reload`
- `uv run ruff check .`
- `uv run ruff format --check .`
- `uv run pytest`
- `python3 scripts/validate_knowledge_base.py`
