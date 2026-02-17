#!/usr/bin/env python3
"""Structural architecture lint with remediation-first errors."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def display_layer(layer: str) -> str:
    special = {"ui": "UI", "api": "API"}
    return special.get(layer, layer.title())


def load_layers_config(root: Path) -> tuple[dict[str, object] | None, list[str]]:
    errors: list[str] = []
    layers_path = root / "docs" / "architecture" / "layers.json"
    if not layers_path.exists():
        return None, [
            "docs/architecture/layers.json is missing. Remediation: add executable layer mapping and Providers rules."
        ]

    try:
        config = json.loads(layers_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, [f"docs/architecture/layers.json is invalid JSON. Remediation: fix syntax ({exc})."]

    layer_order = config.get("layerOrder")
    layer_paths = config.get("layerPaths")
    providers = config.get("providers")
    if not isinstance(layer_order, list) or not all(isinstance(item, str) for item in layer_order):
        errors.append("layers.json: layerOrder must be a list of strings.")
    if not isinstance(layer_paths, dict):
        errors.append("layers.json: layerPaths must be an object.")
    if not isinstance(providers, dict):
        errors.append("layers.json: providers must be an object.")

    if errors:
        return None, errors

    expected_keys = set(layer_order) | {"providers"}
    missing_paths = [key for key in sorted(expected_keys) if key not in layer_paths]
    if missing_paths:
        errors.append(f"layers.json: layerPaths missing entries: {', '.join(missing_paths)}.")

    allowed_importers = providers.get("allowedImporters")
    allowed_dependencies = providers.get("allowedDependencies")
    if not isinstance(allowed_importers, list) or not all(isinstance(item, str) for item in allowed_importers):
        errors.append("layers.json: providers.allowedImporters must be a string list.")
    if not isinstance(allowed_dependencies, list) or not all(isinstance(item, str) for item in allowed_dependencies):
        errors.append("layers.json: providers.allowedDependencies must be a string list.")

    if isinstance(allowed_importers, list):
        unknown = [name for name in allowed_importers if name not in expected_keys]
        if unknown:
            errors.append(f"layers.json: providers.allowedImporters contains unknown layers: {', '.join(unknown)}.")
    if isinstance(allowed_dependencies, list):
        unknown = [name for name in allowed_dependencies if name not in expected_keys]
        if unknown:
            errors.append(f"layers.json: providers.allowedDependencies contains unknown layers: {', '.join(unknown)}.")

    return (None, errors) if errors else (config, [])


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    arch_path = root / "ARCHITECTURE.md"
    errors: list[str] = []

    config, config_errors = load_layers_config(root)
    if config is None:
        errors.extend(config_errors)
        layer_chain = ""
    else:
        layer_order = config["layerOrder"]
        layer_chain = " -> ".join(display_layer(layer) for layer in layer_order)

    if not arch_path.exists():
        errors.append("ARCHITECTURE.md is missing. Remediation: add the architecture map with layer and boundary rules.")
    else:
        text = arch_path.read_text(encoding="utf-8")
        if layer_chain and layer_chain not in text:
            errors.append(
                f"Layer chain missing or changed. Remediation: keep exact chain '{layer_chain}' aligned with docs/architecture/layers.json."
            )

        if "Providers" not in text:
            errors.append(
                "Providers boundary rule missing. Remediation: document that cross-cutting concerns enter only via Providers interfaces."
            )

        if "docs/architecture/layers.json" not in text:
            errors.append(
                "ARCHITECTURE.md must reference docs/architecture/layers.json. Remediation: link to executable layer mapping config."
            )

    active_readme = root / "docs" / "exec-plans" / "active" / "README.md"
    completed_readme = root / "docs" / "exec-plans" / "completed" / "README.md"

    for readme, requirement in [(active_readme, "progress log"), (completed_readme, "decision log")]:
        if not readme.exists():
            errors.append(
                f"{readme.relative_to(root)} is missing. Remediation: create it and define {requirement} expectations."
            )
            continue

        text = readme.read_text(encoding="utf-8").lower()
        if requirement not in text:
            errors.append(
                f"{readme.relative_to(root)} must mention '{requirement}'. Remediation: add explicit logging guidance."
            )

    if errors:
        for error in errors:
            print(
                "[ARCH-LINT] "
                f"rule=architecture.validation | violation={error} | "
                "remediation=Follow ARCHITECTURE.md and docs/architecture/layers.json contracts. | "
                "doc_link=docs/architecture/layers.json"
            )
        return 1

    print("[OK] architecture rules validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
