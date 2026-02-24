.PHONY: check format lint test knowledge architecture layers ci-doc-sync noncritical budget

format:
	uv run ruff format --check .

lint:
	uv run ruff check .

test:
	uv run pytest

knowledge:
	python3 scripts/validate_knowledge_base.py

architecture:
	python3 scripts/check_architecture_rules.py

layers:
	python3 scripts/check_layer_dependencies.py

ci-doc-sync:
	python3 scripts/check_ci_docs_sync.py

noncritical:
	python3 scripts/run_non_critical_checks.py

budget:
	python3 scripts/budget_check.py

check: format lint test knowledge architecture layers ci-doc-sync budget
