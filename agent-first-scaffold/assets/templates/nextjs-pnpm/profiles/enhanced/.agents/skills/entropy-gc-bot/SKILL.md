---
name: entropy-gc-bot
description: Run recurring cleanup checks, create low-risk PRs, and gate automerge with allowlist enforcement.
---

# Entropy GC Bot

## Workflow
1. Run doc/quality refresh scripts in write mode.
2. Verify allowlist with `python3 scripts/check_automerge_allowlist.py`.
3. Open PR via workflow automation.
4. Enable automerge only if allowlist passes.

## Notes
- Repairs must be semantic (real markdown links), not token stuffing.
- `last_verified` is intentional metadata and should not be auto-refreshed by gardening.
