#!/usr/bin/env python3
"""Detect and optionally repair documentation drift with machine-readable reports."""

from __future__ import annotations

import argparse
import json
import posixpath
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


def parse_frontmatter(text: str) -> tuple[dict[str, str], int, int]:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        return {}, -1, -1

    metadata: dict[str, str] = {}
    end_idx = -1
    for idx, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end_idx = idx
            break
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip('"')

    if end_idx == -1:
        return {}, -1, -1
    return metadata, 0, end_idx


def upsert_frontmatter(text: str, owner: str, last_verified: str) -> str:
    lines = text.splitlines()
    metadata, start, end = parse_frontmatter(text)

    if start == -1:
        body = text.strip("\n")
        return "\n".join(
            [
                "---",
                f"owner: {owner}",
                f"last_verified: {last_verified}",
                "---",
                "",
                body,
                "",
            ]
        )

    metadata["owner"] = owner
    metadata.setdefault("last_verified", last_verified)

    rebuilt = ["---"]
    for key in sorted(metadata):
        rebuilt.append(f"{key}: {metadata[key]}")
    rebuilt.append("---")

    suffix = lines[end + 1 :]
    return "\n".join(rebuilt + suffix) + "\n"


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


def crosslink_requirements(template: str | None) -> dict[str, list[str]]:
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
    return requirements


def clean_link_target(raw_link: str) -> str:
    return raw_link.split("#", 1)[0].split("?", 1)[0].strip()


def normalize_relative(rel: str) -> str:
    return posixpath.normpath(rel).replace("\\", "/").lstrip("./")


def resolve_reference(source_rel: str, link: str) -> str:
    source_parent = Path(source_rel).parent.as_posix()
    if link.startswith("/"):
        return normalize_relative(link.lstrip("/"))
    return normalize_relative(posixpath.join(source_parent, link))


def has_crosslink(source_rel: str, text: str, token: str) -> bool:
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


def render_relative_link(source_rel: str, target_token: str) -> str:
    source_parent = Path(source_rel).parent.as_posix()
    target = target_token.rstrip("/")
    rel = posixpath.relpath(target, source_parent if source_parent else ".")
    rel = normalize_relative(rel)
    if target_token.endswith("/") and not rel.endswith("/"):
        rel = f"{rel}/"
    return rel


def find_broken_links(root: Path, source: Path, text: str) -> list[str]:
    broken: list[str] = []
    for raw_link in LINK_PATTERN.findall(text):
        link = raw_link.strip()
        if not link or link.startswith("#"):
            continue
        if link.startswith(("http://", "https://", "mailto:")):
            continue

        link_path = clean_link_target(link)
        if not link_path:
            continue

        if link_path.startswith("/"):
            target = (root / link_path.lstrip("/")).resolve()
        else:
            target = (source.parent / link_path).resolve()

        if not target.exists():
            broken.append(link)
    return broken


def collect_findings(root: Path, template: str | None, stale_days: int) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    docs_root = root / "docs"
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
            metadata, _, _ = parse_frontmatter(text)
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
                    if verified_date < (date.today() - timedelta(days=stale_days)):
                        findings.append(
                            {
                                "type": "stale_metadata",
                                "file": rel,
                                "severity": "medium",
                                "message": f"last_verified is older than {stale_days} days ({last_verified})",
                                "remediation": "Re-verify doc and update last_verified intentionally.",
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

    requirements = crosslink_requirements(template)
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
            if not has_crosslink(rel, text, token):
                findings.append(
                    {
                        "type": "missing_crosslink_token",
                        "file": rel,
                        "severity": "medium",
                        "message": f"Missing cross-link reference: {token}",
                        "remediation": "Add a semantic markdown link to the referenced doc/path",
                    }
                )

    return findings


def apply_low_risk_repairs(root: Path, template: str | None) -> list[dict[str, str]]:
    repairs: list[dict[str, str]] = []
    today = date.today().isoformat()

    for rel in sorted(metadata_targets(root, template)):
        path = root / rel
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        metadata, _, _ = parse_frontmatter(text)

        owner = metadata.get("owner", "").strip() or "docs-steward"
        last_verified = metadata.get("last_verified", "").strip() or today

        new_text = upsert_frontmatter(text, owner=owner, last_verified=last_verified)
        if new_text != text:
            path.write_text(new_text, encoding="utf-8")
            repairs.append(
                {
                    "type": "metadata_repair",
                    "file": rel,
                    "action": "updated owner and preserved last_verified",
                }
            )

    requirements = crosslink_requirements(template)
    for rel, tokens in requirements.items():
        path = root / rel
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        missing = [token for token in tokens if not has_crosslink(rel, text, token)]
        if not missing:
            continue

        lines = [text.rstrip(), "", "## Auto Repairs"]
        for token in missing:
            link = render_relative_link(rel, token)
            lines.append(f"- Added reference: [{token}]({link})")
        lines.append("")
        path.write_text("\n".join(lines), encoding="utf-8")
        repairs.append(
            {
                "type": "crosslink_repair",
                "file": rel,
                "action": "appended semantic markdown cross-links",
            }
        )

    return repairs


def write_report(destination: str, report: dict) -> None:
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if destination == "stdout":
        print(payload)
        return

    out = Path(destination).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(payload + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--report", default="stdout")
    parser.add_argument("--stale-days", type=int, default=30)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    template = load_template(root)

    findings_before = collect_findings(root, template, args.stale_days)
    repairs: list[dict[str, str]] = []

    if args.write:
        repairs = apply_low_risk_repairs(root, template)

    findings_after = collect_findings(root, template, args.stale_days)

    report = {
        "tool": "doc_gardening",
        "root": str(root),
        "writeMode": bool(args.write),
        "summary": {
            "pre_repair_findings": len(findings_before),
            "post_repair_findings": len(findings_after),
            "high": sum(1 for f in findings_after if f["severity"] == "high"),
            "medium": sum(1 for f in findings_after if f["severity"] == "medium"),
            "repairs_applied": len(repairs),
        },
        "repairs": repairs,
        "findings": findings_after,
    }

    write_report(args.report, report)

    if args.check and findings_after:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
