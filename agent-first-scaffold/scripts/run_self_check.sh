#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INIT="$ROOT/scripts/init_scaffold.py"
VALIDATE="$ROOT/scripts/validate_scaffold.py"
SKILL_MD="$ROOT/SKILL.md"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

expect_exit_code() {
  local expected="$1"
  shift

  set +e
  "$@"
  local rc=$?
  set -e

  if [[ "$rc" -ne "$expected" ]]; then
    echo "[FAIL] Expected exit code $expected but got $rc for command: $*"
    exit 1
  fi
}

expect_success() {
  "$@"
}

echo "[1/20] Validate nextjs-pnpm base scaffold"
NEXT_BASE="$TMP_DIR/nextjs-base"
expect_success python3 "$INIT" --template nextjs-pnpm --profile base --target "$NEXT_BASE" --project-name "nextjs-base"
expect_success python3 "$VALIDATE" --target "$NEXT_BASE" --report stdout >/dev/null

echo "[2/20] Validate fastapi-uv base scaffold"
FASTAPI_BASE="$TMP_DIR/fastapi-base"
expect_success python3 "$INIT" --template fastapi-uv --profile base --target "$FASTAPI_BASE" --project-name "fastapi-base"
expect_success python3 "$VALIDATE" --target "$FASTAPI_BASE" --report stdout >/dev/null

echo "[3/20] Ensure git-only target is accepted"
GIT_ONLY="$TMP_DIR/git-only"
mkdir -p "$GIT_ONLY/.git"
expect_success python3 "$INIT" --template nextjs-pnpm --profile base --target "$GIT_ONLY" --project-name "git-only"

echo "[4/20] Ensure non-empty target returns exit code 2"
NON_EMPTY="$TMP_DIR/non-empty"
mkdir -p "$NON_EMPTY"
touch "$NON_EMPTY/placeholder.txt"
expect_exit_code 2 python3 "$INIT" --template nextjs-pnpm --profile base --target "$NON_EMPTY" --project-name "non-empty"

echo "[5/20] Ensure AGENTS.md length/link violations fail validation"
BROKEN_AGENTS="$TMP_DIR/broken-agents"
expect_success python3 "$INIT" --template nextjs-pnpm --profile base --target "$BROKEN_AGENTS" --project-name "broken-agents"
for i in $(seq 1 70); do
  echo "extra-line-$i" >> "$BROKEN_AGENTS/AGENTS.md"
done
expect_exit_code 1 python3 "$VALIDATE" --target "$BROKEN_AGENTS" --report stdout >/dev/null

BROKEN_AGENTS_LINK="$TMP_DIR/broken-agents-link"
expect_success python3 "$INIT" --template nextjs-pnpm --profile base --target "$BROKEN_AGENTS_LINK" --project-name "broken-agents-link"
python3 - <<'PY' "$BROKEN_AGENTS_LINK/AGENTS.md"
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
path.write_text(text.replace("docs/product-specs/index.md", "docs/product-specs/missing.md"), encoding="utf-8")
PY
expect_exit_code 1 python3 "$VALIDATE" --target "$BROKEN_AGENTS_LINK" --report stdout >/dev/null

echo "[6/20] Ensure missing docs/exec-plans fails validation"
BROKEN_DOCS="$TMP_DIR/broken-docs"
expect_success python3 "$INIT" --template fastapi-uv --profile base --target "$BROKEN_DOCS" --project-name "broken-docs"
rm -rf "$BROKEN_DOCS/docs/exec-plans"
expect_exit_code 1 python3 "$VALIDATE" --target "$BROKEN_DOCS" --report stdout >/dev/null

echo "[7/20] Ensure code-level layer and Providers violations fail validation"
BROKEN_LAYERS_NEXT="$TMP_DIR/broken-layers-next"
expect_success python3 "$INIT" --template nextjs-pnpm --profile base --target "$BROKEN_LAYERS_NEXT" --project-name "broken-layers-next"
mkdir -p "$BROKEN_LAYERS_NEXT/runtime"
cat > "$BROKEN_LAYERS_NEXT/runtime/internal.ts" <<'TS'
export const runtimeSecret = "runtime";
TS
cat > "$BROKEN_LAYERS_NEXT/app/violation.ts" <<'TS'
import { runtimeSecret } from "../runtime/internal";
export const leaked = runtimeSecret;
TS
expect_exit_code 1 python3 "$VALIDATE" --target "$BROKEN_LAYERS_NEXT" --report stdout >/dev/null

BROKEN_LAYERS_FASTAPI="$TMP_DIR/broken-layers-fastapi"
expect_success python3 "$INIT" --template fastapi-uv --profile base --target "$BROKEN_LAYERS_FASTAPI" --project-name "broken-layers-fastapi"
mkdir -p "$BROKEN_LAYERS_FASTAPI/app/repo"
cat > "$BROKEN_LAYERS_FASTAPI/app/repo/internal.py" <<'PY'
repo_secret = "repo"
PY
cat > "$BROKEN_LAYERS_FASTAPI/app/violation.py" <<'PY'
from app.repo.internal import repo_secret

leaked = repo_secret
PY
expect_exit_code 1 python3 "$VALIDATE" --target "$BROKEN_LAYERS_FASTAPI" --report stdout >/dev/null

BROKEN_PROVIDERS_IMPORTER="$TMP_DIR/broken-providers-importer"
expect_success python3 "$INIT" --template nextjs-pnpm --profile base --target "$BROKEN_PROVIDERS_IMPORTER" --project-name "broken-providers-importer"
mkdir -p "$BROKEN_PROVIDERS_IMPORTER/config" "$BROKEN_PROVIDERS_IMPORTER/providers"
cat > "$BROKEN_PROVIDERS_IMPORTER/providers/auth.ts" <<'TS'
export const tokenProvider = "provider";
TS
cat > "$BROKEN_PROVIDERS_IMPORTER/config/illegal.ts" <<'TS'
import { tokenProvider } from "../providers/auth";
export const value = tokenProvider;
TS
expect_exit_code 1 python3 "$VALIDATE" --target "$BROKEN_PROVIDERS_IMPORTER" --report stdout >/dev/null

BROKEN_PROVIDERS_DEPS="$TMP_DIR/broken-providers-deps"
expect_success python3 "$INIT" --template nextjs-pnpm --profile base --target "$BROKEN_PROVIDERS_DEPS" --project-name "broken-providers-deps"
mkdir -p "$BROKEN_PROVIDERS_DEPS/providers" "$BROKEN_PROVIDERS_DEPS/repo"
cat > "$BROKEN_PROVIDERS_DEPS/repo/data.ts" <<'TS'
export const repoData = "repo";
TS
cat > "$BROKEN_PROVIDERS_DEPS/providers/illegal.ts" <<'TS'
import { repoData } from "../repo/data";
export const value = repoData;
TS
expect_exit_code 1 python3 "$VALIDATE" --target "$BROKEN_PROVIDERS_DEPS" --report stdout >/dev/null

echo "[8/20] Ensure missing CI layer-dependency step fails validation"
BROKEN_CI_LAYER="$TMP_DIR/broken-ci-layer"
expect_success python3 "$INIT" --template nextjs-pnpm --profile base --target "$BROKEN_CI_LAYER" --project-name "broken-ci-layer"
python3 - <<'PY' "$BROKEN_CI_LAYER/.github/workflows/ci.yml"
from pathlib import Path
import sys

path = Path(sys.argv[1])
lines = path.read_text(encoding="utf-8").splitlines()
out = []
skip = False
for line in lines:
    if "Validate layer dependencies" in line:
        skip = True
        continue
    if skip and "python3 scripts/check_layer_dependencies.py" in line:
        skip = False
        continue
    out.append(line)
path.write_text("\n".join(out) + "\n", encoding="utf-8")
PY
expect_exit_code 1 python3 "$VALIDATE" --target "$BROKEN_CI_LAYER" --report stdout >/dev/null

echo "[9/20] Ensure missing core CI checks fail validation"
BROKEN_CI_CORE="$TMP_DIR/broken-ci-core"
expect_success python3 "$INIT" --template fastapi-uv --profile base --target "$BROKEN_CI_CORE" --project-name "broken-ci-core"
python3 - <<'PY' "$BROKEN_CI_CORE/.github/workflows/ci.yml"
from pathlib import Path
import sys

path = Path(sys.argv[1])
lines = path.read_text(encoding="utf-8").splitlines()
out = []
skip = False
for line in lines:
    stripped = line.strip()
    if stripped in {"- name: Ruff lint", "- name: Ruff format check", "- name: Tests"}:
        skip = True
        continue
    if skip and (
        "uv run ruff check ." in stripped
        or "uv run ruff format --check ." in stripped
        or "uv run pytest" in stripped
    ):
        skip = False
        continue
    out.append(line)
path.write_text("\n".join(out) + "\n", encoding="utf-8")
PY
expect_exit_code 1 python3 "$VALIDATE" --target "$BROKEN_CI_CORE" --report stdout >/dev/null

echo "[10/20] Ensure stale metadata fails validation"
BROKEN_METADATA="$TMP_DIR/broken-metadata"
expect_success python3 "$INIT" --template nextjs-pnpm --profile base --target "$BROKEN_METADATA" --project-name "broken-metadata"
python3 - <<'PY' "$BROKEN_METADATA/docs/design-docs/index.md"
from pathlib import Path
import re
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
updated = re.sub(r"last_verified:\s*\d{4}-\d{2}-\d{2}", "last_verified: 2025-01-01", text, count=1)
path.write_text(updated, encoding="utf-8")
PY
expect_exit_code 1 python3 "$VALIDATE" --target "$BROKEN_METADATA" --report stdout >/dev/null

echo "[11/20] Validate enhanced profile and merge-mode behavior"
NEXT_ENHANCED="$TMP_DIR/nextjs-enhanced"
expect_success python3 "$INIT" --template nextjs-pnpm --profile enhanced --target "$NEXT_ENHANCED" --project-name "nextjs-enhanced"
[[ -f "$NEXT_ENHANCED/.github/workflows/doc-gardening.yml" ]]
[[ -f "$NEXT_ENHANCED/.github/workflows/quality-grade-refresh.yml" ]]
[[ -f "$NEXT_ENHANCED/scripts/create_worktree.sh" ]]
expect_success python3 "$VALIDATE" --target "$NEXT_ENHANCED" --report stdout >/dev/null

STRICT_NONCRIT="$TMP_DIR/strict-noncritical"
expect_success python3 "$INIT" --template nextjs-pnpm --profile enhanced --target "$STRICT_NONCRIT" --project-name "strict-noncritical" --merge-mode strict
echo "TODO(stale-doc)" >> "$STRICT_NONCRIT/docs/product-specs/index.md"
expect_exit_code 1 python3 "$STRICT_NONCRIT/scripts/run_non_critical_checks.py"

THROUGHPUT_NONCRIT="$TMP_DIR/throughput-noncritical"
expect_success python3 "$INIT" --template nextjs-pnpm --profile enhanced --target "$THROUGHPUT_NONCRIT" --project-name "throughput-noncritical" --merge-mode throughput
echo "TODO(stale-doc)" >> "$THROUGHPUT_NONCRIT/docs/product-specs/index.md"
expect_success python3 "$THROUGHPUT_NONCRIT/scripts/run_non_critical_checks.py" --report "$THROUGHPUT_NONCRIT/.codex/reports/noncritical-checks.json"
[[ -f "$THROUGHPUT_NONCRIT/.codex/followups/noncritical-checks.md" ]]
[[ -f "$THROUGHPUT_NONCRIT/.codex/reports/noncritical-checks.json" ]]

echo "[12/20] Ensure lockfiles are generated and kept in scaffold"
[[ -f "$NEXT_BASE/pnpm-lock.yaml" ]]
[[ -f "$FASTAPI_BASE/uv.lock" ]]

echo "[13/20] Ensure generated scaffolds do not contain bytecode artifacts"
if find "$NEXT_BASE" "$FASTAPI_BASE" -type f \( -name "*.pyc" -o -name "*.pyo" -o -name "*.pyd" \) | grep -q .; then
  echo "[FAIL] Bytecode artifact detected in generated scaffold"
  exit 1
fi

echo "[14/20] Verify bilingual trigger phrases in SKILL.md"
grep -q "bootstrap" "$SKILL_MD"
grep -q "初始化脚手架" "$SKILL_MD"

echo "[15/20] Ensure enhanced nextjs includes embedded skills and harness files"
for required in \
  ".agents/skills/knowledge-base-steward/SKILL.md" \
  ".agents/skills/architecture-and-taste-guards/SKILL.md" \
  ".agents/skills/worktree-dev-harness/SKILL.md" \
  ".agents/skills/ui-legibility-harness/SKILL.md" \
  ".agents/skills/observability-harness/SKILL.md" \
  ".agents/skills/evidence-recorder/SKILL.md" \
  ".agents/skills/pr-and-review-ops/SKILL.md" \
  ".agents/skills/ci-triage-and-recovery/SKILL.md" \
  ".agents/skills/entropy-gc-bot/SKILL.md" \
  "scripts/worktree_up.py" \
  "scripts/worktree_down.py" \
  "scripts/ui_run_playwright.mjs" \
  "scripts/obs_query.py" \
  "scripts/evidence_record.py" \
  "scripts/ci_triage.py" \
  "scripts/check_automerge_allowlist.py" \
  "docs/architecture/golden-principles.md" \
  ".harness/observability/docker-compose.yml"
do
  [[ -f "$NEXT_ENHANCED/$required" ]]
done

echo "[16/20] Validate harness CLI help and worktree lifecycle"
expect_success python3 "$NEXT_ENHANCED/scripts/worktree_up.py" --help >/dev/null
expect_success python3 "$NEXT_ENHANCED/scripts/worktree_down.py" --help >/dev/null
expect_success node "$NEXT_ENHANCED/scripts/ui_run_playwright.mjs" --help >/dev/null
expect_success bash "$NEXT_ENHANCED/scripts/obs_up.sh" --help >/dev/null
expect_success bash "$NEXT_ENHANCED/scripts/obs_down.sh" --help >/dev/null
expect_success python3 "$NEXT_ENHANCED/scripts/obs_query.py" --help >/dev/null
expect_success python3 "$NEXT_ENHANCED/scripts/evidence_record.py" --help >/dev/null
expect_success python3 "$NEXT_ENHANCED/scripts/pr_create.py" --help >/dev/null
expect_success python3 "$NEXT_ENHANCED/scripts/pr_sync_followups.py" --help >/dev/null
expect_success python3 "$NEXT_ENHANCED/scripts/ci_triage.py" --help >/dev/null
expect_success python3 "$NEXT_ENHANCED/scripts/check_automerge_allowlist.py" --help >/dev/null
expect_success python3 "$NEXT_ENHANCED/scripts/check_taste_invariants.py" --help >/dev/null

WORKTREE_TASK="selfcheck-worktree"
expect_success python3 "$NEXT_ENHANCED/scripts/worktree_up.py" --task "$WORKTREE_TASK" --start-cmd "python3 -m http.server {port}" >/dev/null
[[ -f "$NEXT_ENHANCED/.worktrees/$WORKTREE_TASK/state.json" ]]
expect_success python3 "$NEXT_ENHANCED/scripts/worktree_down.py" --task "$WORKTREE_TASK" --remove-worktree >/dev/null
[[ ! -f "$NEXT_ENHANCED/.worktrees/$WORKTREE_TASK/state.json" ]]

echo "[17/20] Ensure doc_gardening write mode repairs low-risk drift"
DOC_WRITE="$TMP_DIR/doc-gardening-write"
expect_success python3 "$INIT" --template nextjs-pnpm --profile enhanced --target "$DOC_WRITE" --project-name "doc-gardening-write"
python3 - <<'PY' "$DOC_WRITE/docs/references/tooling.md" "$DOC_WRITE/docs/design-docs/index.md"
from pathlib import Path
import re
import sys

tooling = Path(sys.argv[1])
index = Path(sys.argv[2])

text = tooling.read_text(encoding="utf-8")
text = re.sub(r"last_verified:\\s*\\d{4}-\\d{2}-\\d{2}", "last_verified: 2025-01-01", text, count=1)
tooling.write_text(text, encoding="utf-8")

index_text = index.read_text(encoding="utf-8")
index_text = index_text.replace("docs/references/ci-and-lint.md", "docs/references/missing-ci-and-lint.md")
index.write_text(index_text, encoding="utf-8")
PY
expect_success python3 "$DOC_WRITE/scripts/doc_gardening.py" --write --report "$DOC_WRITE/.codex/reports/doc-gardening-write.json"
expect_success python3 "$DOC_WRITE/scripts/doc_gardening.py" --check --report stdout >/dev/null
grep -q "\"repairs_applied\":" "$DOC_WRITE/.codex/reports/doc-gardening-write.json"

echo "[18/20] Ensure automerge allowlist guards non-doc changes"
expect_success python3 "$NEXT_ENHANCED/scripts/check_automerge_allowlist.py" --paths "docs/quality/gradecard.md,.codex/reports/x.json" --report stdout >/dev/null
expect_exit_code 1 python3 "$NEXT_ENHANCED/scripts/check_automerge_allowlist.py" --paths "scripts/hack.py" --report stdout >/dev/null

echo "[19/20] Ensure UI/observability evidence commands produce artifacts"
cat > "$NEXT_ENHANCED/ui_scenarios/self-check.json" <<'JSON'
{
  "url": "data:text/html,<html><body><h1>Smoke</h1></body></html>",
  "actions": [],
  "expectText": "Smoke"
}
JSON
expect_success node "$NEXT_ENHANCED/scripts/ui_run_playwright.mjs" --scenario ui_scenarios/self-check.json --task selfcheck-ui >/dev/null
[[ -f "$NEXT_ENHANCED/.codex/artifacts/ui/selfcheck-ui/report.json" ]]
expect_success python3 "$NEXT_ENHANCED/scripts/obs_query.py" --kind promql --query up --mock --report "$NEXT_ENHANCED/.codex/artifacts/obs/selfcheck-query.json" >/dev/null
[[ -f "$NEXT_ENHANCED/.codex/artifacts/obs/selfcheck-query.json" ]]

echo "[20/20] Ensure evidence recorder and CI triage produce reports"
expect_success python3 "$NEXT_ENHANCED/scripts/evidence_record.py" --issue selfcheck-issue --dry-run >/dev/null
[[ -f "$NEXT_ENHANCED/.codex/artifacts/evidence/selfcheck-issue/before_after.md" ]]
mkdir -p "$NEXT_ENHANCED/.codex/reports"
cat > "$NEXT_ENHANCED/.codex/reports/ci-failure.log" <<'LOG'
error Command failed with exit code 1.
eslint found 2 problems.
LOG
expect_success python3 "$NEXT_ENHANCED/scripts/ci_triage.py" --log-file "$NEXT_ENHANCED/.codex/reports/ci-failure.log" --report "$NEXT_ENHANCED/.codex/reports/ci-triage.json" >/dev/null
grep -q "\"category\": \"lint\"" "$NEXT_ENHANCED/.codex/reports/ci-triage.json"

echo "[OK] All self-check scenarios passed"
