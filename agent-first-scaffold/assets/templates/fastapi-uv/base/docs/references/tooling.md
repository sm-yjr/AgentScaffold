---
owner: developer-experience
last_verified: {{GENERATED_DATE}}
---

# Tooling Reference

Related docs: [ARCHITECTURE.md](../../ARCHITECTURE.md), [docs/references/ci-and-lint.md](ci-and-lint.md), [docs/RELIABILITY.md](../RELIABILITY.md), [docs/SECURITY.md](../SECURITY.md)

Core tools:

- FastAPI
- uv
- Ruff
- pytest

Reliability/Security entrypoints:

- [`python3 scripts/budget_check.py`](../../scripts/budget_check.py)
- `python3 scripts/check_architecture_rules.py`
- `python3 scripts/check_layer_dependencies.py`

Enhanced profile adds full harness entrypoints and repo-embedded skills.
See [docs/references/harness-skills.md](harness-skills.md) when profile is `enhanced`.
