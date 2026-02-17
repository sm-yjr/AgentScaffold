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

echo "[1/14] Validate nextjs-pnpm base scaffold"
NEXT_BASE="$TMP_DIR/nextjs-base"
expect_success python3 "$INIT" --template nextjs-pnpm --profile base --target "$NEXT_BASE" --project-name "nextjs-base"
expect_success python3 "$VALIDATE" --target "$NEXT_BASE" --report stdout >/dev/null

echo "[2/14] Validate fastapi-uv base scaffold"
FASTAPI_BASE="$TMP_DIR/fastapi-base"
expect_success python3 "$INIT" --template fastapi-uv --profile base --target "$FASTAPI_BASE" --project-name "fastapi-base"
expect_success python3 "$VALIDATE" --target "$FASTAPI_BASE" --report stdout >/dev/null

echo "[3/14] Ensure git-only target is accepted"
GIT_ONLY="$TMP_DIR/git-only"
mkdir -p "$GIT_ONLY/.git"
expect_success python3 "$INIT" --template nextjs-pnpm --profile base --target "$GIT_ONLY" --project-name "git-only"

echo "[4/14] Ensure non-empty target returns exit code 2"
NON_EMPTY="$TMP_DIR/non-empty"
mkdir -p "$NON_EMPTY"
touch "$NON_EMPTY/placeholder.txt"
expect_exit_code 2 python3 "$INIT" --template nextjs-pnpm --profile base --target "$NON_EMPTY" --project-name "non-empty"

echo "[5/14] Ensure AGENTS.md length/link violations fail validation"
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

echo "[6/14] Ensure missing docs/exec-plans fails validation"
BROKEN_DOCS="$TMP_DIR/broken-docs"
expect_success python3 "$INIT" --template fastapi-uv --profile base --target "$BROKEN_DOCS" --project-name "broken-docs"
rm -rf "$BROKEN_DOCS/docs/exec-plans"
expect_exit_code 1 python3 "$VALIDATE" --target "$BROKEN_DOCS" --report stdout >/dev/null

echo "[7/14] Ensure code-level layer and Providers violations fail validation"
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

echo "[8/14] Ensure missing CI layer-dependency step fails validation"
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

echo "[9/14] Ensure missing core CI checks fail validation"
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

echo "[10/14] Ensure stale metadata fails validation"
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

echo "[11/14] Validate enhanced profile and merge-mode behavior"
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

echo "[12/14] Ensure lockfiles are generated and kept in scaffold"
[[ -f "$NEXT_BASE/pnpm-lock.yaml" ]]
[[ -f "$FASTAPI_BASE/uv.lock" ]]

echo "[13/14] Ensure generated scaffolds do not contain bytecode artifacts"
if find "$NEXT_BASE" "$FASTAPI_BASE" -type f \( -name "*.pyc" -o -name "*.pyo" -o -name "*.pyd" \) | grep -q .; then
  echo "[FAIL] Bytecode artifact detected in generated scaffold"
  exit 1
fi

echo "[14/14] Verify bilingual trigger phrases in SKILL.md"
grep -q "bootstrap" "$SKILL_MD"
grep -q "初始化脚手架" "$SKILL_MD"

echo "[OK] All self-check scenarios passed"
