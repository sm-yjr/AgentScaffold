#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
usage: obs_down.sh [--task <task>]
USAGE
}

emit_json_error() {
  local error="$1"
  local remediation="$2"
  local details="${3:-}"
  python3 - "$TASK" "$error" "$remediation" "$details" <<'PY'
import json
import sys

task, error, remediation, details = sys.argv[1:5]
payload = {
    "tool": "obs_down",
    "status": "error",
    "task": task if task else "default",
    "error": error,
    "remediation": remediation,
}
if details:
    payload["details"] = details
print(json.dumps(payload, ensure_ascii=False))
PY
}

if [[ "${1:-}" == "--help" ]]; then
  usage
  exit 0
fi

TASK=""
require_value() {
  if [[ $# -lt 2 || -z "${2:-}" || "${2:0:1}" == "-" ]]; then
    emit_json_error "missing value for $1" "Run bash scripts/obs_down.sh --help to inspect required arguments."
    exit 1
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --task)
      require_value "$@"
      TASK="$2"
      shift 2
      ;;
    *)
      emit_json_error "unknown argument: $1" "Run bash scripts/obs_down.sh --help to inspect supported arguments."
      exit 1
      ;;
  esac
done

if [[ -z "$TASK" ]]; then
  TASK="default"
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE="$ROOT/.harness/observability/docker-compose.yml"
STATE_FILE="$ROOT/.codex/state/obs/$TASK.json"

if [[ ! -f "$STATE_FILE" ]]; then
  echo "{\"task\":\"$TASK\",\"stopped\":false,\"reason\":\"state file not found\"}"
  exit 0
fi

PROJECT_NAME="$(python3 - "$STATE_FILE" <<'PY'
import json
import sys
from pathlib import Path

payload = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
print(payload.get("project", ""))
PY
)"

if [[ -z "$PROJECT_NAME" ]]; then
  emit_json_error "invalid state file: missing project name" "Delete the broken state file and re-run obs_up to recreate it."
  exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
  emit_json_error \
    "docker command not found" \
    "Install Docker Desktop (or Docker Engine + Compose plugin), then re-run: bash scripts/obs_down.sh --task $TASK"
  exit 2
fi

if ! docker compose version >/dev/null 2>&1; then
  emit_json_error \
    "docker compose plugin not available" \
    "Install the Docker Compose v2 plugin, then re-run: bash scripts/obs_down.sh --task $TASK"
  exit 2
fi

if ! docker info >/dev/null 2>&1; then
  emit_json_error \
    "docker daemon is not reachable" \
    "Start Docker Desktop (or the Docker daemon service), verify 'docker info' succeeds, then re-run obs_down."
  exit 2
fi

if ! compose_output="$(docker compose -p "$PROJECT_NAME" -f "$COMPOSE" down -v 2>&1)"; then
  emit_json_error \
    "docker compose down failed" \
    "Inspect container logs with 'docker compose -p $PROJECT_NAME -f $COMPOSE logs' and retry cleanup." \
    "$compose_output"
  exit 1
fi
rm -f "$STATE_FILE"

echo "{\"task\":\"$TASK\",\"stopped\":true,\"project\":\"$PROJECT_NAME\"}"
