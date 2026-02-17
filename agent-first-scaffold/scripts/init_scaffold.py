#!/usr/bin/env python3
"""Initialize an agent-first scaffold from bundled templates."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

EXIT_SUCCESS = 0
EXIT_NON_EMPTY_TARGET = 2
EXIT_TEMPLATE_RENDER_FAILURE = 3
EXIT_SELF_CHECK_FAILURE = 4
EXIT_INITIAL_COMMIT_FAILURE = 5

VALID_TEMPLATES = {"nextjs-pnpm", "fastapi-uv"}
VALID_PROFILES = {"base", "enhanced"}
VALID_MERGE_MODES = {"strict", "throughput"}
IGNORED_TEMPLATE_DIRS = {"__pycache__"}
IGNORED_TEMPLATE_SUFFIXES = {".pyc", ".pyo", ".pyd"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Initialize an agent-first scaffold")
    parser.add_argument("--template", required=True, choices=sorted(VALID_TEMPLATES))
    parser.add_argument("--profile", required=True, choices=sorted(VALID_PROFILES))
    parser.add_argument("--target", required=True, help="Absolute path to target directory")
    parser.add_argument("--project-name", required=True, help="Project name used in templates")
    parser.add_argument(
        "--merge-mode",
        default="throughput",
        choices=sorted(VALID_MERGE_MODES),
        help="Merge gate mode: throughput records follow-ups; strict blocks on non-critical checks",
    )
    return parser.parse_args()


def resolve_paths(template: str) -> tuple[Path, Path, Path, Path]:
    skill_root = Path(__file__).resolve().parents[1]
    template_root = skill_root / "assets" / "templates" / template
    base_dir = template_root / "base"
    enhanced_dir = template_root / "profiles" / "enhanced"
    return skill_root, base_dir, enhanced_dir, template_root


def ensure_empty_target(target: Path) -> int:
    if not target.is_absolute():
        print(f"[ERROR] --target must be an absolute path: {target}")
        return EXIT_TEMPLATE_RENDER_FAILURE

    if target.exists():
        if not target.is_dir():
            print(f"[ERROR] Target exists but is not a directory: {target}")
            return EXIT_NON_EMPTY_TARGET
        entries = list(target.iterdir())
        if entries:
            git_only = len(entries) == 1 and entries[0].name == ".git"
            if not git_only:
                print(f"[ERROR] Target directory is not empty: {target}")
                return EXIT_NON_EMPTY_TARGET
    else:
        target.mkdir(parents=True, exist_ok=True)

    return EXIT_SUCCESS


def copy_overlay(src: Path, dst: Path) -> None:
    for entry in src.iterdir():
        if entry.name in IGNORED_TEMPLATE_DIRS:
            continue
        if entry.suffix in IGNORED_TEMPLATE_SUFFIXES:
            continue

        src_entry = src / entry.name
        dst_entry = dst / entry.name

        if src_entry.is_dir():
            dst_entry.mkdir(parents=True, exist_ok=True)
            copy_overlay(src_entry, dst_entry)
            continue

        if dst_entry.exists():
            dst_entry.unlink()
        shutil.copy2(src_entry, dst_entry)

        if os.access(src_entry, os.X_OK):
            dst_entry.chmod(dst_entry.stat().st_mode | 0o111)


def render_placeholders(target: Path, placeholders: dict[str, str]) -> None:
    for path in target.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        updated = content
        for key, value in placeholders.items():
            updated = updated.replace(key, value)

        if updated != content:
            path.write_text(updated, encoding="utf-8")


def write_config(target: Path, template: str, profile: str, project_name: str, merge_mode: str) -> None:
    config = {
        "template": template,
        "profile": profile,
        "projectName": project_name,
        "mergeMode": merge_mode,
        "docsAsSourceOfRecord": True,
        "agentsMode": "map",
    }
    config_path = target / "scaffold.config.json"
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


def maybe_init_git_repo(target: Path) -> None:
    subprocess.run(
        ["git", "init", "-q", str(target)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )


def has_head_commit(target: Path) -> bool:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=str(target),
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0


def ensure_initial_commit(target: Path) -> int:
    if has_head_commit(target):
        return EXIT_SUCCESS

    add_result = subprocess.run(
        ["git", "add", "-A"],
        cwd=str(target),
        capture_output=True,
        text=True,
        check=False,
    )
    if add_result.returncode != 0:
        print(add_result.stdout.strip())
        print(add_result.stderr.strip())
        print("[ERROR] Failed to stage scaffold files for the initial commit.")
        return EXIT_INITIAL_COMMIT_FAILURE

    commit_result = subprocess.run(
        [
            "git",
            "-c",
            "user.name=Codex Scaffold",
            "-c",
            "user.email=codex-scaffold@local",
            "commit",
            "-m",
            "chore: initial scaffold",
        ],
        cwd=str(target),
        capture_output=True,
        text=True,
        check=False,
    )
    if commit_result.returncode == 0:
        return EXIT_SUCCESS

    stdout = commit_result.stdout.strip()
    stderr = commit_result.stderr.strip()
    message = f"{stdout}\n{stderr}".strip().lower()
    if "nothing to commit" in message:
        return EXIT_SUCCESS

    print(stdout)
    print(stderr)
    print("[ERROR] Failed to create the initial scaffold commit.")
    return EXIT_INITIAL_COMMIT_FAILURE


def run_self_validation(skill_root: Path, target: Path) -> int:
    validator = skill_root / "scripts" / "validate_scaffold.py"
    result = subprocess.run(
        [sys.executable, str(validator), "--target", str(target), "--report", "stdout"],
        check=False,
    )
    if result.returncode != 0:
        print(f"[ERROR] Scaffold self-validation failed for {target}")
        return EXIT_SELF_CHECK_FAILURE
    return EXIT_SUCCESS


def main() -> int:
    args = parse_args()
    target = Path(args.target).expanduser().resolve()

    target_state = ensure_empty_target(target)
    if target_state != EXIT_SUCCESS:
        return target_state

    skill_root, base_dir, enhanced_dir, template_root = resolve_paths(args.template)
    if not template_root.exists() or not base_dir.exists():
        print(f"[ERROR] Template assets are missing for '{args.template}'")
        return EXIT_TEMPLATE_RENDER_FAILURE

    try:
        copy_overlay(base_dir, target)

        if args.profile == "enhanced":
            if not enhanced_dir.exists():
                print(f"[ERROR] Enhanced profile assets are missing for '{args.template}'")
                return EXIT_TEMPLATE_RENDER_FAILURE
            copy_overlay(enhanced_dir, target)

        placeholders = {
            "{{PROJECT_NAME}}": args.project_name,
            "{{TEMPLATE_ID}}": args.template,
            "{{PROFILE}}": args.profile,
            "{{MERGE_MODE}}": args.merge_mode,
            "{{GENERATED_DATE}}": date.today().isoformat(),
        }
        render_placeholders(target, placeholders)
        write_config(target, args.template, args.profile, args.project_name, args.merge_mode)
        maybe_init_git_repo(target)
    except Exception as exc:  # pragma: no cover - defensive path
        print(f"[ERROR] Failed to render template: {exc}")
        return EXIT_TEMPLATE_RENDER_FAILURE

    validation_state = run_self_validation(skill_root, target)
    if validation_state != EXIT_SUCCESS:
        return validation_state

    commit_state = ensure_initial_commit(target)
    if commit_state != EXIT_SUCCESS:
        return commit_state

    print(f"[OK] Initialized scaffold '{args.template}' ({args.profile}) at {target}")
    return EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
