#!/usr/bin/env python3
"""Detect documentation drift and produce structured findings."""

from __future__ import annotations

import argparse
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path

METADATA_REQUIRED_STATIC = {
    "ARCHITECTURE.md",
    "docs/design-docs/index.md",
    "docs/design-docs/core-beliefs.md",
    "docs/product-specs/index.md",
    "docs/quality/gradecard.md",
    "docs/references/ci-and-lint.md",
    "docs/references/tooling.md",
}

CROSSLINK_REQUIREMENTS = {
    "ARCHITECTURE.md": [
        "docs/design-docs/index.md",
        "docs/exec-plans/",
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
    ],
}


LINK_PATTERN = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def parse_frontmatter(text: str) -> dict[str, str]:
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


def metadata_targets(root: Path, template: str | None) -> set[str]:
    targets = set(METADATA_REQUIRED_STATIC)

    refs_dir = root / "docs" / "references"
    if refs_dir.exists():
        for path in refs_dir.glob("*.md"):
            targets.add(path.relative_to(root).as_posix())

    if template == "nextjs-pnpm":
        targets.add("docs/references/nextjs-pnpm.md")
    elif template == "fastapi-uv":
        targets.add("docs/references/fastapi-uv.md")

    return targets


def find_broken_links(root: Path, source: Path, text: str) -> list[str]:
    broken: list[str] = []
    for raw_link in LINK_PATTERN.findall(text):
        link = raw_link.strip()
        if not link or link.startswith("#"):
            continue
        if link.startswith("http://") or link.startswith("https://"):
            continue
        if link.startswith("mailto:"):
            continue

        link_path = link.split("#", 1)[0].split("?", 1)[0]
        if not link_path:
            continue

        if link_path.startswith("/"):
            target = (root / link_path.lstrip("/")).resolve()
        else:
            target = (source.parent / link_path).resolve()

        if not target.exists():
            broken.append(link)
    return broken


def write_report(destination: str, report: dict) -> None:
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if destination == "stdout":
        print(payload)
        return

    out = Path(destination).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(payload + "\n", encoding="utf-8")


def add_crosslink_findings(root: Path, template: str | None, findings: list[dict[str, str]]) -> None:
    requirements = dict(CROSSLINK_REQUIREMENTS)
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
            findings.append(
                {
                    "type": "missing_crosslink_file",
                    "file": rel,
                    "severity": "high",
                    "message": "File required for cross-link validation is missing",
                    "remediation": "Restore the file or adjust cross-link contract",
                }
            )
            continue

        text = path.read_text(encoding="utf-8")
        for token in tokens:
            if token not in text:
                findings.append(
                    {
                        "type": "missing_crosslink_token",
                        "file": rel,
                        "severity": "medium",
                        "message": f"Missing cross-link token: {token}",
                        "remediation": "Add the missing link/reference token",
                    }
                )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--report", default="stdout")
    parser.add_argument("--stale-days", type=int, default=30)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    docs_root = root / "docs"
    template = load_template(root)

    findings: list[dict[str, str]] = []

    md_files = [root / "ARCHITECTURE.md"]
    md_files.extend(docs_root.rglob("*.md"))

    metadata_required = metadata_targets(root, template)

    for md_file in md_files:
        if not md_file.exists():
            continue

        rel = md_file.relative_to(root).as_posix()
        text = md_file.read_text(encoding="utf-8")

        if "TODO(stale-doc)" in text:
            findings.append(
                {
                    "type": "stale_marker",
                    "file": rel,
                    "severity": "high",
                    "message": "Found TODO(stale-doc) marker",
                    "remediation": "Update content or remove stale marker",
                }
            )

        for broken in find_broken_links(root, md_file, text):
            findings.append(
                {
                    "type": "broken_link",
                    "file": rel,
                    "severity": "high",
                    "message": f"Broken markdown link target: {broken}",
                    "remediation": "Fix link target or remove obsolete link",
                }
            )

        if rel in metadata_required:
            metadata = parse_frontmatter(text)
            owner = metadata.get("owner", "")
            last_verified = metadata.get("last_verified", "")

            if not owner:
                findings.append(
                    {
                        "type": "missing_owner",
                        "file": rel,
                        "severity": "medium",
                        "message": "Required metadata 'owner' is missing",
                        "remediation": "Add owner in top-level frontmatter",
                    }
                )

            if not last_verified:
                findings.append(
                    {
                        "type": "missing_last_verified",
                        "file": rel,
                        "severity": "medium",
                        "message": "Required metadata 'last_verified' is missing",
                        "remediation": "Add last_verified (YYYY-MM-DD) in frontmatter",
                    }
                )
            else:
                try:
                    verified_date = datetime.strptime(last_verified, "%Y-%m-%d").date()
                    if verified_date < (date.today() - timedelta(days=args.stale_days)):
                        findings.append(
                            {
                                "type": "stale_metadata",
                                "file": rel,
                                "severity": "medium",
                                "message": f"last_verified is older than {args.stale_days} days ({last_verified})",
                                "remediation": "Re-verify doc and update last_verified",
                            }
                        )
                except ValueError:
                    findings.append(
                        {
                            "type": "invalid_last_verified",
                            "file": rel,
                            "severity": "medium",
                            "message": f"last_verified has invalid format: {last_verified}",
                            "remediation": "Use YYYY-MM-DD format",
                        }
                    )

    add_crosslink_findings(root, template, findings)

    report = {
        "tool": "doc_gardening",
        "root": str(root),
        "summary": {
            "total_findings": len(findings),
            "high": sum(1 for f in findings if f["severity"] == "high"),
            "medium": sum(1 for f in findings if f["severity"] == "medium"),
        },
        "findings": findings,
    }

    write_report(args.report, report)

    if args.check and findings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
