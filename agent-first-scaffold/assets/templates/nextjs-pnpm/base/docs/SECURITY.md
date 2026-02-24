---
owner: security-engineering
last_verified: {{GENERATED_DATE}}
---

# Security Policy

Related docs: [ARCHITECTURE.md](../ARCHITECTURE.md), [docs/RELIABILITY.md](RELIABILITY.md), [docs/references/tooling.md](references/tooling.md)

## Threat Model Baseline

- Treat all network and user inputs as untrusted at boundaries.
- Keep authentication and secrets access behind explicit providers interfaces.
- Require principle-of-least-privilege for CI credentials and automation tokens.

## Sensitive Data Handling

- Do not commit secrets, tokens, or production credentials.
- Mask or redact sensitive fields in logs before persistence.
- Prefer short-lived credentials and environment-based injection.

## Dependency and Supply Chain Policy

- Use committed lockfiles and frozen installs in CI.
- Pin security-critical tooling versions where reproducibility matters.
- Investigate high/critical advisories before merge.

## Mechanical Checks

- `python3 scripts/check_architecture_rules.py` and `python3 scripts/check_layer_dependencies.py` enforce trust boundaries.
- CI must run `python3 scripts/validate_knowledge_base.py` and `python3 scripts/check_ci_docs_sync.py`.
- Risky automerge paths are blocked by `python3 scripts/check_automerge_allowlist.py`.

## Verification

- Re-verify this document when auth, data classification, dependency policy, or CI permissions change.
