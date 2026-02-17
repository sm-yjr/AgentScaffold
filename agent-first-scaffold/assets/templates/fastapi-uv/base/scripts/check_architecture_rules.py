#!/usr/bin/env python3
"""Structural architecture lint with remediation-first errors."""

from __future__ import annotations

import json
import sys
from pathlib import Path

EXPECTED_CHAIN = "Types -> Config -> Repo -> Service -> Runtime -> API"
EXPECTED_LAYER_ORDER = ["types", "config", "repo", "service", "runtime", "api"]
EXPECTED_PROVIDER_IMPORTERS = {"service", "runtime"}
EXPECTED_PROVIDER_DEPENDENCIES = {"types", "config", "providers"}


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    arch_path = root / "ARCHITECTURE.md"
    errors: list[str] = []

    if not arch_path.exists():
        errors.append(
            "ARCHITECTURE.md is missing. Remediation: add the architecture map with layer and boundary rules."
        )
    else:
        text = arch_path.read_text(encoding="utf-8")

        if EXPECTED_CHAIN not in text:
            errors.append(
                "Layer chain missing or changed. Remediation: keep exact chain 'Types -> Config -> Repo -> Service -> Runtime -> API'."
            )

        if "Providers" not in text:
            errors.append(
                "Providers boundary rule missing. Remediation: document that cross-cutting concerns enter only via Providers interfaces."
            )

        if "docs/architecture/layers.json" not in text:
            errors.append(
                "ARCHITECTURE.md must reference docs/architecture/layers.json. "
                "Remediation: link to executable layer mapping config."
            )

    layers_path = root / "docs" / "architecture" / "layers.json"
    if not layers_path.exists():
        errors.append(
            "docs/architecture/layers.json is missing. Remediation: add executable layer mapping and Providers rules."
        )
    else:
        try:
            config = json.loads(layers_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(
                "docs/architecture/layers.json is invalid JSON. "
                f"Remediation: fix syntax ({exc})."
            )
            config = None

        if config is not None:
            layer_order = config.get("layerOrder")
            if layer_order != EXPECTED_LAYER_ORDER:
                errors.append(
                    "Layer order mismatch in docs/architecture/layers.json. "
                    "Remediation: keep exact order ['types', 'config', 'repo', 'service', 'runtime', 'api']."
                )

            providers = config.get("providers", {})
            raw_importers = providers.get("allowedImporters", [])
            raw_dependencies = providers.get("allowedDependencies", [])

            importers = set(raw_importers) if isinstance(raw_importers, list) else set()
            dependencies = set(raw_dependencies) if isinstance(raw_dependencies, list) else set()

            if importers != EXPECTED_PROVIDER_IMPORTERS:
                errors.append(
                    "Providers importers mismatch in docs/architecture/layers.json. "
                    "Remediation: set providers.allowedImporters to ['service', 'runtime']."
                )

            if dependencies != EXPECTED_PROVIDER_DEPENDENCIES:
                errors.append(
                    "Providers dependency boundary mismatch in docs/architecture/layers.json. "
                    "Remediation: set providers.allowedDependencies to ['types', 'config', 'providers']."
                )

    active_readme = root / "docs" / "exec-plans" / "active" / "README.md"
    completed_readme = root / "docs" / "exec-plans" / "completed" / "README.md"

    for readme, requirement in [
        (active_readme, "progress log"),
        (completed_readme, "decision log"),
    ]:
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
