#!/usr/bin/env python3
"""Validate layer dependency directions in code imports."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

IMPORT_PATTERNS = [
    re.compile(r"import\s+.+?\s+from\s+['\"]([^'\"]+)['\"]"),
    re.compile(r"export\s+.+?\s+from\s+['\"]([^'\"]+)['\"]"),
    re.compile(r"require\(\s*['\"]([^'\"]+)['\"]\s*\)"),
]


def normalize_path(value: str) -> str:
    return value.replace("\\", "/").strip("/")


def load_layers_config(root: Path) -> tuple[dict | None, list[str]]:
    config_path = root / "docs" / "architecture" / "layers.json"
    errors: list[str] = []
    if not config_path.exists():
        return None, ["missing docs/architecture/layers.json"]

    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, [f"invalid docs/architecture/layers.json: {exc}"]

    layer_order = config.get("layerOrder")
    layer_paths = config.get("layerPaths")
    providers = config.get("providers")
    scan = config.get("scan")

    if not isinstance(layer_order, list) or not all(isinstance(x, str) for x in layer_order):
        errors.append("layers.json: layerOrder must be a list of strings")
    if not isinstance(layer_paths, dict):
        errors.append("layers.json: layerPaths must be an object")
    if not isinstance(providers, dict):
        errors.append("layers.json: providers must be an object")
    if not isinstance(scan, dict):
        errors.append("layers.json: scan must be an object")

    if errors:
        return None, errors

    required_layers = set(layer_order)
    required_layers.add("providers")
    missing_layers = [layer for layer in sorted(required_layers) if layer not in layer_paths]
    if missing_layers:
        errors.append(f"layers.json: missing layerPaths entries: {', '.join(missing_layers)}")

    for layer, prefixes in layer_paths.items():
        if not isinstance(prefixes, list) or not all(isinstance(x, str) and x for x in prefixes):
            errors.append(f"layers.json: layerPaths.{layer} must be a non-empty string list")

    allowed_importers = providers.get("allowedImporters")
    allowed_dependencies = providers.get("allowedDependencies")
    if not isinstance(allowed_importers, list) or not all(isinstance(x, str) for x in allowed_importers):
        errors.append("layers.json: providers.allowedImporters must be a string list")
    if not isinstance(allowed_dependencies, list) or not all(isinstance(x, str) for x in allowed_dependencies):
        errors.append("layers.json: providers.allowedDependencies must be a string list")

    file_suffixes = scan.get("fileSuffixes")
    skip_dirs = scan.get("skipDirs")
    if not isinstance(file_suffixes, list) or not all(isinstance(x, str) for x in file_suffixes):
        errors.append("layers.json: scan.fileSuffixes must be a string list")
    if not isinstance(skip_dirs, list) or not all(isinstance(x, str) for x in skip_dirs):
        errors.append("layers.json: scan.skipDirs must be a string list")

    return (None, errors) if errors else (config, [])


def compile_layer_prefixes(layer_paths: dict[str, list[str]]) -> dict[str, list[str]]:
    compiled: dict[str, list[str]] = {}
    for layer, prefixes in layer_paths.items():
        normalized = sorted({normalize_path(prefix) for prefix in prefixes}, key=len, reverse=True)
        compiled[layer] = [prefix for prefix in normalized if prefix]
    return compiled


def layer_from_relative_path(rel_path: str, layer_prefixes: dict[str, list[str]]) -> str | None:
    normalized = normalize_path(rel_path)
    for layer, prefixes in layer_prefixes.items():
        for prefix in prefixes:
            if (
                normalized == prefix
                or normalized.startswith(f"{prefix}/")
                or normalized.startswith(f"{prefix}.")
            ):
                return layer
    return None


def should_scan(path: Path, file_suffixes: set[str], skip_dirs: set[str]) -> bool:
    if path.suffix not in file_suffixes:
        return False
    return not any(part in skip_dirs for part in path.parts)


def resolve_relative_import(
    importer: Path,
    target: str,
    root: Path,
    layer_prefixes: dict[str, list[str]],
    file_suffixes: set[str],
) -> str | None:
    normalized_target = target.replace("\\", "/")
    if normalized_target.startswith("@/"):
        normalized_target = normalized_target[2:]
        candidate = (root / normalized_target).resolve()
    elif normalized_target.startswith("/"):
        candidate = (root / normalized_target.lstrip("/")).resolve()
    elif normalized_target.startswith("."):
        candidate = (importer.parent / normalized_target).resolve()
    else:
        return None

    candidates = [candidate]
    for suffix in file_suffixes:
        candidates.append(candidate.with_suffix(suffix))
        candidates.append(candidate / f"index{suffix}")

    for path_candidate in candidates:
        try:
            rel = path_candidate.relative_to(root).as_posix()
        except ValueError:
            continue
        layer = layer_from_relative_path(rel, layer_prefixes)
        if layer is not None:
            return layer
    return None


def layer_from_target(
    target: str,
    importer: Path,
    root: Path,
    layer_order: list[str],
    layer_prefixes: dict[str, list[str]],
    file_suffixes: set[str],
) -> str | None:
    by_path = resolve_relative_import(importer, target, root, layer_prefixes, file_suffixes)
    if by_path is not None:
        return by_path

    normalized = target.lower().replace("\\", "/")
    parts = [part for part in re.split(r"[\./_-]+", normalized) if part]
    if "providers" in parts:
        return "providers"

    for layer in layer_order:
        if layer in parts:
            return layer

    # Path-based fallback for aliases like app/* where layer name is not in path.
    is_path_like = "/" in normalized or normalized.startswith((".", "@"))
    if not is_path_like:
        return None

    for layer, prefixes in layer_prefixes.items():
        for prefix in prefixes:
            prefix_tokens = [part for part in prefix.split("/") if part]
            if prefix_tokens and all(token in parts for token in prefix_tokens):
                return layer

    return None


def iter_import_targets(text: str) -> list[str]:
    targets: list[str] = []
    for pattern in IMPORT_PATTERNS:
        targets.extend(pattern.findall(text))
    return targets


def validate_file(
    path: Path,
    root: Path,
    layer_order: list[str],
    layer_index: dict[str, int],
    layer_prefixes: dict[str, list[str]],
    providers_allowed_importers: set[str],
    providers_allowed_dependencies: set[str],
    file_suffixes: set[str],
    errors: list[str],
) -> None:
    importer_layer = layer_from_relative_path(path.relative_to(root).as_posix(), layer_prefixes)
    if importer_layer is None:
        return

    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return

    for target in iter_import_targets(text):
        imported_layer = layer_from_target(target, path, root, layer_order, layer_prefixes, file_suffixes)
        if imported_layer is None:
            continue

        if importer_layer == "providers":
            if imported_layer not in providers_allowed_dependencies:
                rel = path.relative_to(root)
                errors.append(
                    "providers boundary violation in "
                    f"{rel}: Providers imports '{imported_layer}' via '{target}'. "
                    "Remediation: keep Providers dependencies within "
                    f"{sorted(providers_allowed_dependencies)} in docs/architecture/layers.json."
                )
            continue

        if imported_layer == "providers":
            if importer_layer not in providers_allowed_importers:
                rel = path.relative_to(root)
                errors.append(
                    "providers boundary violation in "
                    f"{rel}: layer '{importer_layer}' imports Providers via '{target}'. "
                    "Remediation: only layers "
                    f"{sorted(providers_allowed_importers)} may import Providers per docs/architecture/layers.json."
                )
            continue

        if importer_layer not in layer_index or imported_layer not in layer_index:
            continue

        importer_index = layer_index[importer_layer]
        imported_index = layer_index[imported_layer]
        same_or_next = imported_index in {importer_index, importer_index + 1}
        if not same_or_next:
            rel = path.relative_to(root)
            errors.append(
                "layer dependency violation in "
                f"{rel}: layer '{importer_layer}' imports '{imported_layer}' via '{target}'. "
                "Remediation: keep dependencies same-layer or next-layer only per docs/architecture/layers.json."
            )


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    config, config_errors = load_layers_config(root)
    if config is None:
        for error in config_errors:
            print(
                "[LAYER-LINT] "
                f"rule=layer.config | violation={error} | "
                "remediation=Fix docs/architecture/layers.json schema and required keys. | "
                "doc_link=docs/architecture/layers.json"
            )
        return 1

    layer_order = config["layerOrder"]
    layer_index = {name: idx for idx, name in enumerate(layer_order)}
    layer_prefixes = compile_layer_prefixes(config["layerPaths"])
    providers_allowed_importers = set(config["providers"]["allowedImporters"])
    providers_allowed_dependencies = set(config["providers"]["allowedDependencies"])
    file_suffixes = set(config["scan"]["fileSuffixes"])
    skip_dirs = set(config["scan"]["skipDirs"])

    errors: list[str] = []

    for path in root.rglob("*"):
        if not path.is_file() or not should_scan(path, file_suffixes, skip_dirs):
            continue
        validate_file(
            path,
            root,
            layer_order,
            layer_index,
            layer_prefixes,
            providers_allowed_importers,
            providers_allowed_dependencies,
            file_suffixes,
            errors,
        )

    if errors:
        for error in errors:
            print(
                "[LAYER-LINT] "
                f"rule=layer.dependency | violation={error} | "
                "remediation=Keep imports same-layer or next-layer and respect Providers boundaries. | "
                "doc_link=docs/architecture/layers.json"
            )
        return 1

    print("[OK] layer dependencies validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
