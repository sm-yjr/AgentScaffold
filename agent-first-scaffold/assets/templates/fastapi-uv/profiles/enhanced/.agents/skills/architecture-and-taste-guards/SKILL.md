---
name: architecture-and-taste-guards
description: Enforce layer boundaries, Providers constraints, and taste invariants using remediation-first lint output.
---

# Architecture and Taste Guards

## Overview
Keep code quality enforceable with mechanical guardrails.

## Preconditions
- `ARCHITECTURE.md` and `docs/architecture/layers.json` exist

## Workflow
1. Run `python3 scripts/check_architecture_rules.py`.
2. Run `python3 scripts/check_layer_dependencies.py`.
3. Run `python3 scripts/check_taste_invariants.py`.
4. Apply remediation from lint output, with `layers.json` as the single architecture source of truth.

## Output Contract
- Deterministic lint output with `rule`, `violation`, `remediation`, `doc_link`

## Validation
- CI + local lint scripts must pass

## Failure Modes
- Missing docs contracts
- Layer dependency drift

## Escalation
Escalate only when rule changes require architecture decisions.
