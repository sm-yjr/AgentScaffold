#!/usr/bin/env python3
"""Validate knowledge-base shape in generated repositories."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import json
import posixpath
import re
import sys
from pathlib import Path

REQUIRED = [
    "AGENTS.md",
    "ARCHITECTURE.md",
    "docs/design-docs/index.md",
    "docs/design-docs/core-beliefs.md",
    "docs/exec-plans/active/.gitkeep",
    "docs/exec-plans/active/README.md",
    "docs/exec-plans/completed/.gitkeep",
    "docs/exec-plans/completed/README.md",
    "docs/exec-plans/tech-debt-tracker.md",
    "docs/generated/db-schema.md",
    "docs/product-specs/index.md",
    "docs/RELIABILITY.md",
    "docs/SECURITY.md",
    "docs/quality/budgets.json",
    "docs/quality/gradecard.md",
]

REQUIRED_LINKS = [
    "ARCHITECTURE.md",
    "docs/design-docs/index.md",
    "docs/design-docs/core-beliefs.md",
    "docs/exec-plans/tech-debt-tracker.md",
    "docs/product-specs/index.md",
    "docs/RELIABILITY.md",
    "docs/SECURITY.md",
    "docs/quality/gradecard.md",
]

STATIC_METADATA_REQUIRED = {
    "ARCHITECTURE.md",
    "docs/design-docs/index.md",
    "docs/design-docs/core-beliefs.md",
    "docs/product-specs/index.md",
    "docs/RELIABILITY.md",
    "docs/SECURITY.md",
    "docs/quality/gradecard.md",
    "docs/references/ci-and-lint.md",
    "docs/references/tooling.md",
}

STALE_DAYS = 90
LINK_PATTERN = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def parse_top_level_metadata(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        return {}

    metadata: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip('"')
    return metadata


def load_template(root: Path) -> str | None:
    cfg_path = root / "scaffold.config.json"
    if not cfg_path.exists():
        return None

    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None

    template = cfg.get("template")
    if template not in {"nextjs-pnpm", "fastapi-uv"}:
        return None
    return template


def validate_metadata(path: Path, root: Path, errors: list[str]) -> None:
    rel = path.relative_to(root).as_posix()
    text = path.read_text(encoding="utf-8")
    metadata = parse_top_level_metadata(text)

    owner = metadata.get("owner")
    if not owner:
        errors.append(f"{rel} missing metadata owner")

    last_verified = metadata.get("last_verified")
    if not last_verified:
        errors.append(f"{rel} missing metadata last_verified")
        return

    try:
        verified_date = datetime.strptime(last_verified, "%Y-%m-%d").date()
    except ValueError:
        errors.append(f"{rel} invalid last_verified format: {last_verified}")
        return

    cutoff = date.today() - timedelta(days=STALE_DAYS)
    if verified_date < cutoff:
        errors.append(
            f"{rel} is stale (last_verified={last_verified}, threshold={STALE_DAYS} days)"
        )


def metadata_targets(root: Path, template: str | None) -> set[str]:
    targets = set(STATIC_METADATA_REQUIRED)

    refs_dir = root / "docs" / "references"
    if refs_dir.exists():
        for path in refs_dir.glob("*.md"):
            targets.add(path.relative_to(root).as_posix())

    if template == "nextjs-pnpm":
        targets.add("docs/references/nextjs-pnpm.md")
    elif template == "fastapi-uv":
        targets.add("docs/references/fastapi-uv.md")

    return targets


def clean_link_target(raw_link: str) -> str:
    return raw_link.split("#", 1)[0].split("?", 1)[0].strip()


def normalize_relative(rel: str) -> str:
    return posixpath.normpath(rel).replace("\\", "/").lstrip("./")


def resolve_reference(source_rel: str, link: str) -> str:
    source_parent = Path(source_rel).parent.as_posix()
    if link.startswith("/"):
        return normalize_relative(link.lstrip("/"))
    return normalize_relative(posixpath.join(source_parent, link))


def has_semantic_crosslink(source_rel: str, text: str, token: str) -> bool:
    raw_token = token.rstrip("/")
    token_candidates = {
        normalize_relative(raw_token),
        resolve_reference(source_rel, raw_token),
    }
    expects_directory = token.endswith("/")

    for raw_link in LINK_PATTERN.findall(text):
        link = clean_link_target(raw_link)
        if not link or link.startswith(("http://", "https://", "mailto:")):
            continue
        resolved = resolve_reference(source_rel, link).rstrip("/")
        if expects_directory:
            if any(resolved == candidate or resolved.startswith(f"{candidate}/") for candidate in token_candidates):
                return True
        elif resolved in token_candidates:
            return True
    return False


def validate_crosslinks(root: Path, template: str | None, errors: list[str]) -> None:
    requirements = {
        "ARCHITECTURE.md": [
            "docs/design-docs/index.md",
            "docs/exec-plans/",
            "docs/RELIABILITY.md",
            "docs/SECURITY.md",
        ],
        "docs/design-docs/index.md": [
            "core-beliefs.md",
            "docs/product-specs/index.md",
            "docs/references/ci-and-lint.md",
        ],
        "docs/design-docs/core-beliefs.md": [
            "AGENTS.md",
            "ARCHITECTURE.md",
        ],
        "docs/product-specs/index.md": [
            "docs/design-docs/index.md",
            "docs/quality/gradecard.md",
        ],
        "docs/quality/gradecard.md": [
            "docs/exec-plans/tech-debt-tracker.md",
        ],
        "docs/references/ci-and-lint.md": [
            ".github/workflows/ci.yml",
            "scripts/check_ci_docs_sync.py",
        ],
        "docs/references/tooling.md": [
            "docs/references/ci-and-lint.md",
            "ARCHITECTURE.md",
            "docs/RELIABILITY.md",
            "docs/SECURITY.md",
            "scripts/budget_check.py",
        ],
        "docs/RELIABILITY.md": [
            "docs/quality/budgets.json",
            "docs/SECURITY.md",
        ],
        "docs/SECURITY.md": [
            "docs/RELIABILITY.md",
        ],
    }

    if template == "nextjs-pnpm":
        requirements["docs/references/nextjs-pnpm.md"] = [
            "docs/design-docs/index.md",
            "docs/references/tooling.md",
        ]
    elif template == "fastapi-uv":
        requirements["docs/references/fastapi-uv.md"] = [
            "docs/design-docs/index.md",
            "docs/references/tooling.md",
        ]

    for rel, tokens in requirements.items():
        path = root / rel
        if not path.exists():
            errors.append(f"missing {rel} for crosslink validation")
            continue

        text = path.read_text(encoding="utf-8")
        for token in tokens:
            if not has_semantic_crosslink(rel, text, token):
                errors.append(f"{rel} missing semantic cross-link: {token}")


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    errors: list[str] = []

    template = load_template(root)

    for rel in REQUIRED:
        if not (root / rel).exists():
            errors.append(f"missing required path: {rel}")

    index_path = root / "docs" / "design-docs" / "index.md"
    if index_path.exists():
        index_text = index_path.read_text(encoding="utf-8")
        if "core-beliefs.md" not in index_text:
            errors.append("docs/design-docs/index.md must link to core-beliefs.md")
    else:
        errors.append("missing docs/design-docs/index.md")

    active_readme = root / "docs" / "exec-plans" / "active" / "README.md"
    if active_readme.exists():
        active_text = active_readme.read_text(encoding="utf-8").lower()
        if "progress log" not in active_text:
            errors.append("docs/exec-plans/active/README.md must define a progress log")
    else:
        errors.append("missing docs/exec-plans/active/README.md")

    completed_readme = root / "docs" / "exec-plans" / "completed" / "README.md"
    if completed_readme.exists():
        completed_text = completed_readme.read_text(encoding="utf-8").lower()
        if "decision log" not in completed_text:
            errors.append("docs/exec-plans/completed/README.md must define a decision log")
    else:
        errors.append("missing docs/exec-plans/completed/README.md")

    for rel in sorted(metadata_targets(root, template)):
        path = root / rel
        if path.exists():
            validate_metadata(path, root, errors)
        else:
            errors.append(f"missing {rel} for metadata validation")

    validate_crosslinks(root, template, errors)

    agents = root / "AGENTS.md"
    if agents.exists():
        text = agents.read_text(encoding="utf-8")
        line_count = len(text.splitlines())
        if line_count < 80 or line_count > 130:
            errors.append(f"AGENTS.md line count out of range: {line_count}")

        for link in REQUIRED_LINKS:
            if link not in text:
                errors.append(f"AGENTS.md missing map link: {link}")
    else:
        errors.append("missing AGENTS.md")

    if errors:
        for error in errors:
            print(f"[ERROR] {error}")
        return 1

    print("[OK] knowledge base structure is valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
