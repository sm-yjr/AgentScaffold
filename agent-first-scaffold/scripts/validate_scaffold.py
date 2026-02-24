#!/usr/bin/env python3
"""Validate agent-first scaffold invariants."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None

REQUIRED_COMMON_FILES = [
    "AGENTS.md",
    "ARCHITECTURE.md",
    "docs/architecture/layers.json",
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
    ".github/workflows/ci.yml",
    "scripts/budget_check.py",
    "scripts/run_non_critical_checks.py",
    "scripts/validate_knowledge_base.py",
    "scripts/check_architecture_rules.py",
    "scripts/check_layer_dependencies.py",
    "scripts/check_ci_docs_sync.py",
    "scaffold.config.json",
]

REQUIRED_AGENT_LINKS = [
    "ARCHITECTURE.md",
    "docs/design-docs/index.md",
    "docs/design-docs/core-beliefs.md",
    "docs/exec-plans/tech-debt-tracker.md",
    "docs/product-specs/index.md",
    "docs/RELIABILITY.md",
    "docs/SECURITY.md",
    "docs/quality/gradecard.md",
]

ENHANCED_REQUIRED_FILES = [
    ".github/workflows/doc-gardening.yml",
    ".github/workflows/quality-grade-refresh.yml",
    "scripts/doc_gardening.py",
    "scripts/quality_grade_refresh.py",
    "scripts/create_worktree.sh",
    "scripts/pr_merge.py",
]

NEXTJS_ENHANCED_SKILL_FILES = [
    ".agents/skills/knowledge-base-steward/SKILL.md",
    ".agents/skills/architecture-and-taste-guards/SKILL.md",
    ".agents/skills/worktree-dev-harness/SKILL.md",
    ".agents/skills/ui-legibility-harness/SKILL.md",
    ".agents/skills/observability-harness/SKILL.md",
    ".agents/skills/evidence-recorder/SKILL.md",
    ".agents/skills/pr-and-review-ops/SKILL.md",
    ".agents/skills/ci-triage-and-recovery/SKILL.md",
    ".agents/skills/entropy-gc-bot/SKILL.md",
    ".agents/skills/merge-ops/SKILL.md",
]

NEXTJS_ENHANCED_HARNESS_FILES = [
    ".gitignore",
    ".harness/observability/docker-compose.yml",
    ".harness/observability/prometheus.yml",
    ".harness/observability/tempo.yaml",
    ".harness/observability/otelcol-config.yaml",
    "docs/architecture/golden-principles.md",
    "ui_scenarios/smoke.json",
    "scripts/new_exec_plan.py",
    "scripts/close_exec_plan.py",
    "scripts/update_docs_index.py",
    "scripts/find_free_port.py",
    "scripts/worktree_up.py",
    "scripts/worktree_down.py",
    "scripts/ui_run_playwright.mjs",
    "scripts/obs_up.sh",
    "scripts/obs_down.sh",
    "scripts/obs_query.py",
    "scripts/evidence_record.py",
    "scripts/pr_create.py",
    "scripts/pr_sync_followups.py",
    "scripts/pr_merge.py",
    "scripts/ci_triage.py",
    "scripts/check_automerge_allowlist.py",
    "scripts/check_taste_invariants.py",
]

FASTAPI_ENHANCED_SKILL_FILES = [
    ".agents/skills/knowledge-base-steward/SKILL.md",
    ".agents/skills/architecture-and-taste-guards/SKILL.md",
    ".agents/skills/worktree-dev-harness/SKILL.md",
    ".agents/skills/ui-legibility-harness/SKILL.md",
    ".agents/skills/observability-harness/SKILL.md",
    ".agents/skills/evidence-recorder/SKILL.md",
    ".agents/skills/pr-and-review-ops/SKILL.md",
    ".agents/skills/ci-triage-and-recovery/SKILL.md",
    ".agents/skills/entropy-gc-bot/SKILL.md",
    ".agents/skills/merge-ops/SKILL.md",
]

FASTAPI_ENHANCED_HARNESS_FILES = [
    ".gitignore",
    ".harness/observability/docker-compose.yml",
    ".harness/observability/prometheus.yml",
    ".harness/observability/tempo.yaml",
    ".harness/observability/otelcol-config.yaml",
    "docs/architecture/golden-principles.md",
    "docs/references/harness-skills.md",
    "ui_scenarios/smoke.json",
    "scripts/new_exec_plan.py",
    "scripts/close_exec_plan.py",
    "scripts/update_docs_index.py",
    "scripts/find_free_port.py",
    "scripts/worktree_up.py",
    "scripts/worktree_down.py",
    "scripts/ui_run_playwright.mjs",
    "scripts/obs_up.sh",
    "scripts/obs_down.sh",
    "scripts/obs_query.py",
    "scripts/evidence_record.py",
    "scripts/pr_create.py",
    "scripts/pr_sync_followups.py",
    "scripts/pr_merge.py",
    "scripts/ci_triage.py",
    "scripts/check_automerge_allowlist.py",
    "scripts/check_taste_invariants.py",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate generated scaffold")
    parser.add_argument("--target", required=True, help="Absolute path of scaffold directory")
    parser.add_argument(
        "--report",
        default="stdout",
        help="Either 'stdout' or an absolute path to write JSON report",
    )
    return parser.parse_args()


def add_check(report: dict, name: str, passed: bool, details: str) -> None:
    report["checks"].append({"name": name, "passed": passed, "details": details})
    if not passed:
        report["errors"].append(f"{name}: {details}")


def ensure_paths(report: dict, root: Path, rel_paths: list[str]) -> None:
    missing = [p for p in rel_paths if not (root / p).exists()]
    add_check(
        report,
        "required-paths",
        not missing,
        "all required common paths exist" if not missing else f"missing: {', '.join(missing)}",
    )


def validate_config(report: dict, root: Path) -> tuple[str | None, str | None]:
    path = root / "scaffold.config.json"
    if not path.exists():
        add_check(report, "scaffold-config", False, "scaffold.config.json not found")
        return None, None

    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        add_check(report, "scaffold-config", False, f"invalid JSON: {exc}")
        return None, None

    expected_keys = {
        "template",
        "profile",
        "projectName",
        "mergeMode",
        "docsAsSourceOfRecord",
        "agentsMode",
    }
    missing_keys = expected_keys - set(config.keys())
    if missing_keys:
        add_check(report, "scaffold-config", False, f"missing keys: {', '.join(sorted(missing_keys))}")
        return None, None

    template = config.get("template")
    profile = config.get("profile")

    valid = (
        template in {"nextjs-pnpm", "fastapi-uv"}
        and profile in {"base", "enhanced"}
        and isinstance(config.get("projectName"), str)
        and bool(config.get("projectName"))
        and config.get("mergeMode") in {"strict", "throughput"}
        and config.get("docsAsSourceOfRecord") is True
        and config.get("agentsMode") == "map"
    )

    add_check(
        report,
        "scaffold-config",
        valid,
        "config is valid" if valid else "config values do not meet contract",
    )

    return template if valid else None, profile if valid else None


def validate_agents_map(report: dict, root: Path) -> None:
    path = root / "AGENTS.md"
    if not path.exists():
        add_check(report, "agents-map", False, "AGENTS.md not found")
        return

    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    line_ok = 80 <= len(lines) <= 130

    missing_links = [link for link in REQUIRED_AGENT_LINKS if link not in text]
    links_ok = not missing_links

    add_check(
        report,
        "agents-line-budget",
        line_ok,
        f"line count {len(lines)} (expected 80-130)",
    )
    add_check(
        report,
        "agents-links",
        links_ok,
        "all required map links found" if links_ok else f"missing links: {', '.join(missing_links)}",
    )


def validate_docs_references(report: dict, root: Path, template: str | None) -> None:
    refs_dir = root / "docs" / "references"
    if not refs_dir.exists() or not refs_dir.is_dir():
        add_check(report, "docs-references", False, "docs/references directory missing")
        return

    md_files = [p for p in refs_dir.iterdir() if p.is_file() and p.suffix == ".md"]
    has_markdown = bool(md_files)
    add_check(
        report,
        "docs-references",
        has_markdown,
        "references markdown files present" if has_markdown else "no markdown references found",
    )

    if template == "nextjs-pnpm":
        add_check(
            report,
            "template-reference",
            (refs_dir / "nextjs-pnpm.md").exists(),
            "nextjs reference present",
        )
    elif template == "fastapi-uv":
        add_check(
            report,
            "template-reference",
            (refs_dir / "fastapi-uv.md").exists(),
            "fastapi reference present",
        )


def validate_docs_crosslinks(report: dict, root: Path) -> None:
    design_index = root / "docs" / "design-docs" / "index.md"
    active_readme = root / "docs" / "exec-plans" / "active" / "README.md"
    completed_readme = root / "docs" / "exec-plans" / "completed" / "README.md"
    gradecard = root / "docs" / "quality" / "gradecard.md"

    if design_index.exists():
        index_text = design_index.read_text(encoding="utf-8")
        add_check(
            report,
            "design-index-crosslink",
            "core-beliefs.md" in index_text,
            "design index links core beliefs",
        )
    else:
        add_check(report, "design-index-crosslink", False, "docs/design-docs/index.md missing")

    if active_readme.exists():
        text = active_readme.read_text(encoding="utf-8").lower()
        add_check(
            report,
            "active-plan-progress-log",
            "progress log" in text,
            "active plans define progress log requirement",
        )
    else:
        add_check(report, "active-plan-progress-log", False, "docs/exec-plans/active/README.md missing")

    if completed_readme.exists():
        text = completed_readme.read_text(encoding="utf-8").lower()
        add_check(
            report,
            "completed-plan-decision-log",
            "decision log" in text,
            "completed plans define decision log requirement",
        )
    else:
        add_check(
            report,
            "completed-plan-decision-log",
            False,
            "docs/exec-plans/completed/README.md missing",
        )

    if gradecard.exists():
        text = gradecard.read_text(encoding="utf-8")
        expected_header = "| Domain | Layer | Grade | Last Updated | Notes |"
        add_check(
            report,
            "quality-gradecard-format",
            expected_header in text,
            "gradecard table header is present",
        )
    else:
        add_check(report, "quality-gradecard-format", False, "docs/quality/gradecard.md missing")


def validate_ci_mechanical_rules(report: dict, root: Path, template: str | None) -> None:
    ci_file = root / ".github" / "workflows" / "ci.yml"
    if not ci_file.exists():
        add_check(report, "ci-mechanical-rules", False, ".github/workflows/ci.yml missing")
        return

    text = ci_file.read_text(encoding="utf-8")
    knowledge_rule = "scripts/validate_knowledge_base.py" in text
    architecture_rule = "scripts/check_architecture_rules.py" in text
    layer_rule = "scripts/check_layer_dependencies.py" in text
    non_critical_rule = "scripts/run_non_critical_checks.py" in text
    ci_docs_sync_rule = "scripts/check_ci_docs_sync.py" in text
    python_setup_rule = "actions/setup-python@v5" in text and 'python-version: "3.12"' in text
    followup_summary_rule = "Append non-critical follow-ups" in text
    followup_artifact_rule = "Upload non-critical follow-ups" in text

    add_check(
        report,
        "ci-knowledge-check",
        knowledge_rule,
        "CI runs knowledge-base validation",
    )
    add_check(
        report,
        "ci-architecture-check",
        architecture_rule,
        "CI runs architecture boundary validation",
    )
    add_check(
        report,
        "ci-layer-check",
        layer_rule,
        "CI runs layer dependency validation",
    )
    add_check(
        report,
        "ci-non-critical-mode-check",
        non_critical_rule,
        "CI runs merge-mode-aware non-critical checks",
    )
    add_check(
        report,
        "ci-docs-sync-check",
        ci_docs_sync_rule,
        "CI runs CI/docs consistency validation",
    )
    add_check(
        report,
        "ci-python-setup-check",
        python_setup_rule,
        "CI sets up Python 3.12 for mechanical scripts",
    )
    add_check(
        report,
        "ci-non-critical-summary-check",
        followup_summary_rule,
        "CI appends non-critical follow-ups to job summary",
    )
    add_check(
        report,
        "ci-non-critical-artifact-check",
        followup_artifact_rule,
        "CI uploads non-critical follow-up artifacts",
    )

    if template == "nextjs-pnpm":
        # Next.js template uses an aggregated check command that includes format/lint/typecheck/test.
        has_aggregate = "pnpm check" in text
        has_frozen_install = "pnpm install --frozen-lockfile" in text
        hard_taste_rule = "check_taste_invariants.py --severity hard" in text
        add_check(
            report,
            "ci-nextjs-frozen-install",
            has_frozen_install,
            "CI installs dependencies with pnpm frozen lockfile mode",
        )
        add_check(
            report,
            "ci-format-check",
            has_aggregate,
            "CI includes format checks via pnpm check",
        )
        add_check(
            report,
            "ci-lint-check",
            has_aggregate,
            "CI includes lint checks via pnpm check",
        )
        add_check(
            report,
            "ci-test-check",
            has_aggregate,
            "CI includes tests via pnpm check",
        )
        add_check(
            report,
            "ci-nextjs-hard-taste-check",
            hard_taste_rule,
            "CI runs hard taste invariants when the taste checker is available",
        )
    elif template == "fastapi-uv":
        format_rule = "uv run ruff format --check ." in text
        lint_rule = "uv run ruff check ." in text
        test_rule = "uv run pytest" in text
        frozen_sync_rule = "uv sync --frozen --dev" in text
        add_check(
            report,
            "ci-fastapi-frozen-sync",
            frozen_sync_rule,
            "CI syncs dependencies with frozen uv lockfile mode",
        )
        add_check(report, "ci-format-check", format_rule, "CI runs Ruff format check")
        add_check(report, "ci-lint-check", lint_rule, "CI runs Ruff lint check")
        add_check(report, "ci-test-check", test_rule, "CI runs pytest")
    else:
        add_check(
            report,
            "ci-format-check",
            False,
            "cannot validate CI format rule without a valid template in scaffold.config.json",
        )
        add_check(
            report,
            "ci-lint-check",
            False,
            "cannot validate CI lint rule without a valid template in scaffold.config.json",
        )
        add_check(
            report,
            "ci-test-check",
            False,
            "cannot validate CI test rule without a valid template in scaffold.config.json",
        )


def validate_otel_logs_pipeline(report: dict, root: Path) -> None:
    compose_path = root / ".harness" / "observability" / "docker-compose.yml"
    otel_path = root / ".harness" / "observability" / "otelcol-config.yaml"

    if not compose_path.exists() or not otel_path.exists():
        add_check(
            report,
            "enhanced-otel-logs-pipeline",
            False,
            "missing observability compose or otel collector config",
        )
        return

    compose_text = compose_path.read_text(encoding="utf-8")
    otel_text = otel_path.read_text(encoding="utf-8")

    has_repo_mount = "/repo:ro" in compose_text
    has_filelog_receiver = "filelog/worktree_dev" in otel_text
    has_logs_pipeline = re.search(r"pipelines:\s*(?:.|\n)*?\n\s+logs:\n", otel_text) is not None
    has_loki_exporter = re.search(r"exporters:\s*(?:.|\n)*?\n\s+loki:\n", otel_text) is not None
    includes_devlog_glob = "/repo/.worktrees/*/dev.log" in otel_text

    valid = (
        has_repo_mount
        and has_filelog_receiver
        and has_logs_pipeline
        and has_loki_exporter
        and includes_devlog_glob
    )
    add_check(
        report,
        "enhanced-otel-logs-pipeline",
        valid,
        "OTEL logs pipeline routes worktree dev.log to Loki"
        if valid
        else "missing one of: /repo mount, filelog receiver, logs pipeline, loki exporter, dev.log include glob",
    )


def run_repo_lints(report: dict, root: Path) -> None:
    checks = [
        ("knowledge-lint-runtime", [sys.executable, "scripts/validate_knowledge_base.py"]),
        ("architecture-lint-runtime", [sys.executable, "scripts/check_architecture_rules.py"]),
        ("layer-dependency-lint-runtime", [sys.executable, "scripts/check_layer_dependencies.py"]),
        ("ci-doc-sync-lint-runtime", [sys.executable, "scripts/check_ci_docs_sync.py"]),
    ]

    for name, command in checks:
        result = subprocess.run(
            command,
            cwd=str(root),
            capture_output=True,
            text=True,
            check=False,
        )
        passed = result.returncode == 0
        details = "lint executed successfully"
        if not passed:
            output = (result.stdout + "\n" + result.stderr).strip()
            details = output if output else f"{name} failed without output"
        add_check(report, name, passed, details)


def validate_template_specific(report: dict, root: Path, template: str | None) -> None:
    if template == "nextjs-pnpm":
        required = [
            "package.json",
            "pnpm-lock.yaml",
            "tsconfig.json",
            "next.config.ts",
            ".prettierrc.json",
            ".eslintrc.json",
            "app/page.tsx",
            "docs/references/harness-skills.md",
            "docs/references/delivery-loop.md",
        ]
        missing = [p for p in required if not (root / p).exists()]
        add_check(
            report,
            "nextjs-files",
            not missing,
            "nextjs files present" if not missing else f"missing: {', '.join(missing)}",
        )

        package_path = root / "package.json"
        if package_path.exists():
            try:
                package_json = json.loads(package_path.read_text(encoding="utf-8"))
                scripts = package_json.get("scripts", {})
                checks = [
                    "format",
                    "lint",
                    "typecheck",
                    "test",
                    "check",
                    "knowledge:check",
                    "architecture:check",
                    "layers:check",
                    "ci-doc-sync:check",
                    "noncritical:check",
                    "budget:check",
                ]
                missing_scripts = [name for name in checks if name not in scripts]
                package_manager = str(package_json.get("packageManager", ""))
                valid = not missing_scripts and package_manager.startswith("pnpm@")
                detail = "package scripts and pnpm config valid"
                if missing_scripts:
                    detail = f"missing scripts: {', '.join(missing_scripts)}"
                elif not package_manager.startswith("pnpm@"):
                    detail = "packageManager must start with pnpm@"
                add_check(report, "nextjs-package-config", valid, detail)
            except Exception as exc:
                add_check(report, "nextjs-package-config", False, f"invalid package.json: {exc}")
        else:
            add_check(report, "nextjs-package-config", False, "package.json missing")

        gitignore_path = root / ".gitignore"
        if gitignore_path.exists():
            gitignore_text = gitignore_path.read_text(encoding="utf-8")
            ignores_pycache = "__pycache__/" in gitignore_text and "*.pyc" in gitignore_text
            lockfile_not_ignored = "pnpm-lock.yaml" not in gitignore_text
            add_check(
                report,
                "nextjs-gitignore-pycache",
                ignores_pycache,
                ".gitignore excludes Python bytecode artifacts",
            )
            add_check(
                report,
                "nextjs-gitignore-lockfile",
                lockfile_not_ignored,
                ".gitignore does not ignore pnpm-lock.yaml",
            )
        else:
            add_check(report, "nextjs-gitignore-pycache", False, ".gitignore missing")
            add_check(report, "nextjs-gitignore-lockfile", False, ".gitignore missing")

    elif template == "fastapi-uv":
        required = [
            "pyproject.toml",
            "uv.lock",
            ".python-version",
            "app/main.py",
            "tests/test_health.py",
        ]
        missing = [p for p in required if not (root / p).exists()]
        add_check(
            report,
            "fastapi-files",
            not missing,
            "fastapi files present" if not missing else f"missing: {', '.join(missing)}",
        )

        pyproject_path = root / "pyproject.toml"
        if pyproject_path.exists() and tomllib is not None:
            try:
                parsed = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
                project = parsed.get("project", {})
                deps = project.get("dependencies", [])
                optional = project.get("optional-dependencies", {})
                has_fastapi = any(dep.startswith("fastapi") for dep in deps)
                has_pytest = "dev" in optional and any(dep.startswith("pytest") for dep in optional["dev"])
                has_ruff = "dev" in optional and any(dep.startswith("ruff") for dep in optional["dev"])
                has_ruff_config = "tool" in parsed and "ruff" in parsed["tool"]
                valid = has_fastapi and has_pytest and has_ruff and has_ruff_config
                detail = "pyproject includes fastapi + ruff + pytest"
                if not valid:
                    detail = "pyproject missing fastapi/ruff/pytest requirements"
                add_check(report, "fastapi-pyproject", valid, detail)
            except Exception as exc:
                add_check(report, "fastapi-pyproject", False, f"invalid pyproject.toml: {exc}")
        elif tomllib is None:
            add_check(report, "fastapi-pyproject", False, "tomllib unavailable in current Python")
        else:
            add_check(report, "fastapi-pyproject", False, "pyproject.toml missing")

        makefile_path = root / "Makefile"
        if makefile_path.exists():
            makefile_text = makefile_path.read_text(encoding="utf-8")
            has_arch_target = "architecture:" in makefile_text
            has_layers_target = "layers:" in makefile_text
            has_ci_doc_sync_target = "ci-doc-sync:" in makefile_text
            has_noncritical_target = "noncritical:" in makefile_text
            has_budget_target = "budget:" in makefile_text
            has_check_dependency = (
                "check: format lint test knowledge architecture layers ci-doc-sync budget" in makefile_text
            )
            add_check(
                report,
                "fastapi-makefile-architecture",
                (
                    has_arch_target
                    and has_layers_target
                    and has_ci_doc_sync_target
                    and has_noncritical_target
                    and has_budget_target
                    and has_check_dependency
                ),
                "Makefile includes architecture/layers/ci-doc-sync/noncritical/budget targets and check wiring",
            )
        else:
            add_check(report, "fastapi-makefile-architecture", False, "Makefile missing")

        gitignore_path = root / ".gitignore"
        if gitignore_path.exists():
            gitignore_text = gitignore_path.read_text(encoding="utf-8")
            ignores_pycache = "__pycache__/" in gitignore_text and "*.pyc" in gitignore_text
            lockfile_not_ignored = "uv.lock" not in gitignore_text
            add_check(
                report,
                "fastapi-gitignore-pycache",
                ignores_pycache,
                ".gitignore excludes Python bytecode artifacts",
            )
            add_check(
                report,
                "fastapi-gitignore-lockfile",
                lockfile_not_ignored,
                ".gitignore does not ignore uv.lock",
            )
        else:
            add_check(report, "fastapi-gitignore-pycache", False, ".gitignore missing")
            add_check(report, "fastapi-gitignore-lockfile", False, ".gitignore missing")

    else:
        add_check(report, "template-specific", False, "unknown or missing template in scaffold config")


def validate_enhanced_profile(report: dict, root: Path, template: str | None, profile: str | None) -> None:
    if profile != "enhanced":
        add_check(report, "enhanced-files", True, "profile is base; enhanced files not required")
        return

    missing = [p for p in ENHANCED_REQUIRED_FILES if not (root / p).exists()]
    add_check(
        report,
        "enhanced-files",
        not missing,
        "all enhanced files present" if not missing else f"missing: {', '.join(missing)}",
    )

    if missing:
        return

    doc_gardening_workflow = root / ".github" / "workflows" / "doc-gardening.yml"
    quality_workflow = root / ".github" / "workflows" / "quality-grade-refresh.yml"

    doc_text = doc_gardening_workflow.read_text(encoding="utf-8")
    quality_text = quality_workflow.read_text(encoding="utf-8")

    add_check(
        report,
        "enhanced-doc-gardening-schedule",
        "schedule:" in doc_text and "scripts/doc_gardening.py" in doc_text and "--report" in doc_text,
        "doc-gardening workflow has schedule and report-producing command",
    )
    add_check(
        report,
        "enhanced-quality-refresh-schedule",
        "schedule:" in quality_text and "scripts/quality_grade_refresh.py --write" in quality_text,
        "quality refresh workflow has schedule and write/report command",
    )
    add_check(
        report,
        "enhanced-doc-gardening-python",
        "actions/setup-python@v5" in doc_text and 'python-version: "3.12"' in doc_text,
        "doc-gardening workflow sets up Python 3.12",
    )
    add_check(
        report,
        "enhanced-quality-refresh-python",
        "actions/setup-python@v5" in quality_text and 'python-version: "3.12"' in quality_text,
        "quality refresh workflow sets up Python 3.12",
    )
    validate_otel_logs_pipeline(report, root)
    if template == "nextjs-pnpm":
        skill_missing = [path for path in NEXTJS_ENHANCED_SKILL_FILES if not (root / path).exists()]
        harness_missing = [path for path in NEXTJS_ENHANCED_HARNESS_FILES if not (root / path).exists()]
        add_check(
            report,
            "enhanced-nextjs-skill-files",
            not skill_missing,
            "all embedded harness skills present"
            if not skill_missing
            else f"missing: {', '.join(skill_missing)}",
        )
        add_check(
            report,
            "enhanced-nextjs-harness-files",
            not harness_missing,
            "all nextjs harness files present"
            if not harness_missing
            else f"missing: {', '.join(harness_missing)}",
        )
        gitignore_path = root / ".gitignore"
        gitignore_text = gitignore_path.read_text(encoding="utf-8") if gitignore_path.exists() else ""
        ignores_harness_artifacts = all(
            token in gitignore_text
            for token in [".worktrees/", ".codex/artifacts/", ".codex/reports/", ".codex/state/"]
        )
        add_check(
            report,
            "enhanced-nextjs-gitignore-harness",
            ignores_harness_artifacts,
            ".gitignore excludes worktree/codex harness artifacts",
        )
        add_check(
            report,
            "enhanced-doc-gardening-closure",
            (
                "actions/upload-artifact@v4" in doc_text
                and "peter-evans/create-pull-request@v7" in doc_text
                and "scripts/check_automerge_allowlist.py" in doc_text
                and "doc-gardening-scan.json" in doc_text
                and "NEED_REPAIR" in doc_text
                and "contents: write" in doc_text
                and "pull-requests: write" in doc_text
            ),
            "doc-gardening workflow scans first, repairs conditionally, and gates PR/automerge by allowlist",
        )
        add_check(
            report,
            "enhanced-quality-refresh-closure",
            (
                "actions/upload-artifact@v4" in quality_text
                and "peter-evans/create-pull-request@v7" in quality_text
                and "scripts/check_automerge_allowlist.py" in quality_text
                and "--max-age-days 7" in quality_text
                and "contents: write" in quality_text
                and "pull-requests: write" in quality_text
            ),
            "quality refresh workflow uploads report artifacts and can create PR with allowlist gating",
        )
        lock_path = root / "pnpm-lock.yaml"
        has_playwright_pin = lock_path.exists() and "playwright@1.52.0" in lock_path.read_text(encoding="utf-8")
        add_check(
            report,
            "enhanced-nextjs-lockfile-playwright",
            has_playwright_pin,
            "enhanced lockfile includes playwright@1.52.0 for frozen installs",
        )

        help_checks = [
            ("enhanced-help-new-exec-plan", [sys.executable, "scripts/new_exec_plan.py", "--help"]),
            ("enhanced-help-close-exec-plan", [sys.executable, "scripts/close_exec_plan.py", "--help"]),
            ("enhanced-help-update-docs-index", [sys.executable, "scripts/update_docs_index.py", "--help"]),
            ("enhanced-help-find-free-port", [sys.executable, "scripts/find_free_port.py", "--help"]),
            ("enhanced-help-worktree-up", [sys.executable, "scripts/worktree_up.py", "--help"]),
            ("enhanced-help-worktree-down", [sys.executable, "scripts/worktree_down.py", "--help"]),
            ("enhanced-help-ui-playwright", ["node", "scripts/ui_run_playwright.mjs", "--help"]),
            ("enhanced-help-obs-up", ["bash", "scripts/obs_up.sh", "--help"]),
            ("enhanced-help-obs-down", ["bash", "scripts/obs_down.sh", "--help"]),
            ("enhanced-help-obs-query", [sys.executable, "scripts/obs_query.py", "--help"]),
            ("enhanced-help-evidence-record", [sys.executable, "scripts/evidence_record.py", "--help"]),
            ("enhanced-help-pr-create", [sys.executable, "scripts/pr_create.py", "--help"]),
            ("enhanced-help-pr-sync", [sys.executable, "scripts/pr_sync_followups.py", "--help"]),
            ("enhanced-help-pr-merge", [sys.executable, "scripts/pr_merge.py", "--help"]),
            ("enhanced-help-ci-triage", [sys.executable, "scripts/ci_triage.py", "--help"]),
            (
                "enhanced-help-check-automerge-allowlist",
                [sys.executable, "scripts/check_automerge_allowlist.py", "--help"],
            ),
            (
                "enhanced-help-check-taste-invariants",
                [sys.executable, "scripts/check_taste_invariants.py", "--help"],
            ),
        ]
        for name, command in help_checks:
            result = subprocess.run(
                command,
                cwd=str(root),
                capture_output=True,
                text=True,
                check=False,
            )
            add_check(
                report,
                name,
                result.returncode == 0,
                "help command executed" if result.returncode == 0 else (result.stderr.strip() or result.stdout.strip()),
            )

    elif template == "fastapi-uv":
        skill_missing = [path for path in FASTAPI_ENHANCED_SKILL_FILES if not (root / path).exists()]
        harness_missing = [path for path in FASTAPI_ENHANCED_HARNESS_FILES if not (root / path).exists()]
        add_check(
            report,
            "enhanced-fastapi-skill-files",
            not skill_missing,
            "all embedded harness skills present"
            if not skill_missing
            else f"missing: {', '.join(skill_missing)}",
        )
        add_check(
            report,
            "enhanced-fastapi-harness-files",
            not harness_missing,
            "all fastapi harness files present"
            if not harness_missing
            else f"missing: {', '.join(harness_missing)}",
        )
        gitignore_path = root / ".gitignore"
        gitignore_text = gitignore_path.read_text(encoding="utf-8") if gitignore_path.exists() else ""
        ignores_harness_artifacts = all(
            token in gitignore_text
            for token in [".worktrees/", ".codex/artifacts/", ".codex/reports/", ".codex/state/"]
        )
        add_check(
            report,
            "enhanced-fastapi-gitignore-harness",
            ignores_harness_artifacts,
            ".gitignore excludes worktree/codex harness artifacts",
        )
        add_check(
            report,
            "enhanced-doc-gardening-closure",
            (
                "actions/upload-artifact@v4" in doc_text
                and "actions/github-script@v7" in doc_text
                and "issues: write" in doc_text
            ),
            "doc-gardening workflow uploads report artifacts and upserts issues",
        )
        add_check(
            report,
            "enhanced-quality-refresh-closure",
            (
                "actions/upload-artifact@v4" in quality_text
                and "peter-evans/create-pull-request@v7" in quality_text
                and "contents: write" in quality_text
                and "pull-requests: write" in quality_text
            ),
            "quality refresh workflow uploads report artifacts and can create PRs",
        )
        help_checks = [
            ("enhanced-help-new-exec-plan", [sys.executable, "scripts/new_exec_plan.py", "--help"]),
            ("enhanced-help-close-exec-plan", [sys.executable, "scripts/close_exec_plan.py", "--help"]),
            ("enhanced-help-update-docs-index", [sys.executable, "scripts/update_docs_index.py", "--help"]),
            ("enhanced-help-find-free-port", [sys.executable, "scripts/find_free_port.py", "--help"]),
            ("enhanced-help-worktree-up", [sys.executable, "scripts/worktree_up.py", "--help"]),
            ("enhanced-help-worktree-down", [sys.executable, "scripts/worktree_down.py", "--help"]),
            ("enhanced-help-ui-playwright", ["node", "scripts/ui_run_playwright.mjs", "--help"]),
            ("enhanced-help-obs-up", ["bash", "scripts/obs_up.sh", "--help"]),
            ("enhanced-help-obs-down", ["bash", "scripts/obs_down.sh", "--help"]),
            ("enhanced-help-obs-query", [sys.executable, "scripts/obs_query.py", "--help"]),
            ("enhanced-help-evidence-record", [sys.executable, "scripts/evidence_record.py", "--help"]),
            ("enhanced-help-pr-create", [sys.executable, "scripts/pr_create.py", "--help"]),
            ("enhanced-help-pr-sync", [sys.executable, "scripts/pr_sync_followups.py", "--help"]),
            ("enhanced-help-pr-merge", [sys.executable, "scripts/pr_merge.py", "--help"]),
            ("enhanced-help-ci-triage", [sys.executable, "scripts/ci_triage.py", "--help"]),
            (
                "enhanced-help-check-automerge-allowlist",
                [sys.executable, "scripts/check_automerge_allowlist.py", "--help"],
            ),
            (
                "enhanced-help-check-taste-invariants",
                [sys.executable, "scripts/check_taste_invariants.py", "--help"],
            ),
        ]
        for name, command in help_checks:
            result = subprocess.run(
                command,
                cwd=str(root),
                capture_output=True,
                text=True,
                check=False,
            )
            add_check(
                report,
                name,
                result.returncode == 0,
                "help command executed" if result.returncode == 0 else (result.stderr.strip() or result.stdout.strip()),
            )
    else:
        add_check(
            report,
            "enhanced-template-check",
            False,
            "unknown enhanced template; unable to validate enhanced profile contract",
        )


def write_report(report: dict, destination: str) -> None:
    data = json.dumps(report, indent=2, ensure_ascii=False)
    if destination == "stdout":
        print(data)
        return

    raw_path = Path(destination).expanduser()
    if not raw_path.is_absolute():
        raise ValueError("--report must be 'stdout' or an absolute path")
    path = raw_path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    target = Path(args.target).expanduser().resolve()

    report = {
        "target": str(target),
        "passed": False,
        "errors": [],
        "warnings": [],
        "checks": [],
    }

    if not target.exists() or not target.is_dir():
        add_check(report, "target-directory", False, "target directory does not exist")
        try:
            write_report(report, args.report)
        except Exception as exc:
            print(f"[ERROR] Failed to write report: {exc}")
        return 1

    add_check(report, "target-directory", True, "target directory exists")
    ensure_paths(report, target, REQUIRED_COMMON_FILES)
    template, profile = validate_config(report, target)
    validate_agents_map(report, target)
    validate_docs_references(report, target, template)
    validate_docs_crosslinks(report, target)
    validate_template_specific(report, target, template)
    validate_ci_mechanical_rules(report, target, template)
    run_repo_lints(report, target)
    validate_enhanced_profile(report, target, template, profile)

    report["passed"] = len(report["errors"]) == 0

    try:
        write_report(report, args.report)
    except Exception as exc:
        print(f"[ERROR] Failed to write report: {exc}")
        return 1

    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
