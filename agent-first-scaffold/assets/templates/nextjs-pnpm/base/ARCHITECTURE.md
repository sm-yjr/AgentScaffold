---
owner: architecture
last_verified: {{GENERATED_DATE}}
---

# Architecture Map

Project: `{{PROJECT_NAME}}`
Template: `{{TEMPLATE_ID}}`
Profile: `{{PROFILE}}`

## Layering Model

- Types
- Config
- Repo
- Service
- Runtime
- UI

Allowed dependencies flow forward through the list above.

Hard rule: `Types -> Config -> Repo -> Service -> Runtime -> UI`.

Executable layer config: `docs/architecture/layers.json`.

- `app/` is mapped to the `UI` layer for framework-aligned structure.
- Cross-cutting concerns (auth, telemetry, flags) must enter only through explicit `Providers` interfaces.
- Only `Service` and `Runtime` may import `Providers`.
- `Providers` may depend only on `Types`, `Config`, or other `Providers`.

## Domain Legibility

- Keep modules small and explicit.
- Keep business terms in types and specs.
- Keep decisions discoverable in [Design Docs](docs/design-docs/index.md) and [Execution Plans](docs/exec-plans/).
- Keep operational and risk posture discoverable in [Reliability](docs/RELIABILITY.md) and [Security](docs/SECURITY.md).

## Mechanical Guardrails

- CI gates validate quality and docs structure.
- `scripts/validate_knowledge_base.py` checks map and docs contract.
- `scripts/check_architecture_rules.py` checks layer chain, Providers rules, and `layers.json` integrity.
- `scripts/check_layer_dependencies.py` validates code import direction using `docs/architecture/layers.json`.
- `scripts/check_ci_docs_sync.py` keeps workflow steps and docs references aligned.
- Enhanced profile adds `docs/architecture/golden-principles.md` and `scripts/check_taste_invariants.py`.
- Enhanced profile includes recurring cleanup workflows with automerge allowlist gates.

## Navigation

- Design map: [docs/design-docs/index.md](docs/design-docs/index.md)
- Active plan flow: [docs/exec-plans/active/README.md](docs/exec-plans/active/README.md)
- Completed plan flow: [docs/exec-plans/completed/README.md](docs/exec-plans/completed/README.md)
- Reliability policy: [docs/RELIABILITY.md](docs/RELIABILITY.md)
- Security policy: [docs/SECURITY.md](docs/SECURITY.md)
