---
name: ui-legibility-harness
description: Run browser scenarios and export DOM/screenshot/video/console/network artifacts for reproducible UI verification.
---

# UI Legibility Harness

## Workflow
1. Ensure app is running (often via worktree harness).
2. Run `node scripts/ui_run_playwright.mjs --scenario ui_scenarios/smoke.json --task <task> [--base-url <url>]`.
3. Inspect artifacts in `.codex/artifacts/ui/<task>/`.

## Output Contract
- `before.png`, `after.png`, `dom-before.html`, `dom-after.html`
- `console.json`, `network.json`, `report.json`
- `navigation.json`, `steps.json`
- On failure: `failure.png`, `failure-dom.html`, `failure-context.json`
