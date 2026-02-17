#!/usr/bin/env python3
"""Validate CI workflow commands stay in sync with docs/references/ci-and-lint.md."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REQUIRED_TOKENS = {
    "nextjs-pnpm": [
        "actions/setup-python@v5",
        "python-version: \"3.12\"",
        "pnpm install --frozen-lockfile",
        "pnpm check",
        "python3 scripts/validate_knowledge_base.py",
        "python3 scripts/check_architecture_rules.py",
        "python3 scripts/check_layer_dependencies.py",
        "python3 scripts/check_ci_docs_sync.py",
        "python3 scripts/check_taste_invariants.py --severity hard",
        "python3 scripts/run_non_critical_checks.py",
        "Append non-critical follow-ups",
        "Upload non-critical follow-ups",
    ],
    "fastapi-uv": [
        "uv run ruff check .",
        "uv run ruff format --check .",
        "uv run pytest",
        "uv sync --frozen --dev",
        "python3 scripts/validate_knowledge_base.py",
        "python3 scripts/check_architecture_rules.py",
        "python3 scripts/check_layer_dependencies.py",
        "python3 scripts/check_ci_docs_sync.py",
        "python3 scripts/run_non_critical_checks.py",
        "Append non-critical follow-ups",
        "Upload non-critical follow-ups",
    ],
}


def load_template(root: Path) -> str | None:
    cfg_path = root / "scaffold.config.json"
    if not cfg_path.exists():
        return None

    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None

    template = cfg.get("template")
    if template not in REQUIRED_TOKENS:
        return None
    return template


def ensure_tokens(label: str, text: str, tokens: list[str], errors: list[str]) -> None:
    for token in tokens:
        if token not in text:
            errors.append(
                f"{label} missing token: {token}. "
                "Remediation: keep CI commands and docs/references/ci-and-lint.md synchronized."
            )


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    ci_path = root / ".github" / "workflows" / "ci.yml"
    docs_path = root / "docs" / "references" / "ci-and-lint.md"

    errors: list[str] = []

    if not ci_path.exists():
        errors.append("missing .github/workflows/ci.yml")
    if not docs_path.exists():
        errors.append("missing docs/references/ci-and-lint.md")

    template = load_template(root)
    if template is None:
        errors.append(
            "unable to determine template from scaffold.config.json. "
            "Remediation: set scaffold.config.json.template to nextjs-pnpm or fastapi-uv."
        )

    if not errors and template is not None:
        tokens = REQUIRED_TOKENS[template]
        ci_text = ci_path.read_text(encoding="utf-8")
        docs_text = docs_path.read_text(encoding="utf-8")

        ensure_tokens("CI workflow", ci_text, tokens, errors)
        ensure_tokens("docs/references/ci-and-lint.md", docs_text, tokens, errors)

        if ".github/workflows/ci.yml" not in docs_text:
            errors.append(
                "docs/references/ci-and-lint.md must reference .github/workflows/ci.yml. "
                "Remediation: add a direct link so agents can jump from docs to executable workflow."
            )

    if errors:
        for error in errors:
            print(f"[CI-DOC-SYNC] {error}")
        return 1

    print("[OK] CI and docs command map are synchronized")
    return 0


if __name__ == "__main__":
    sys.exit(main())
