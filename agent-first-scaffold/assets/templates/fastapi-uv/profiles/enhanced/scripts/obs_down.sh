#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
usage: obs_down.sh [--task <task>]
USAGE
}

if [[ "${1:-}" == "--help" ]]; then
  usage
  exit 0
fi

TASK=""
require_value() {
  if [[ $# -lt 2 || -z "${2:-}" || "${2:0:1}" == "-" ]]; then
    echo "[ERROR] missing value for $1"
    usage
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
      echo "[ERROR] unknown argument: $1"
      usage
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
  echo "[ERROR] invalid state file: missing project name"
  exit 1
fi

docker compose -p "$PROJECT_NAME" -f "$COMPOSE" down -v
rm -f "$STATE_FILE"

echo "{\"task\":\"$TASK\",\"stopped\":true,\"project\":\"$PROJECT_NAME\"}"
