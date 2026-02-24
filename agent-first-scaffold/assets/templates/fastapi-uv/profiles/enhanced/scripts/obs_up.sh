#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
usage: obs_up.sh [--task <task>] [--prom-port <port>] [--loki-port <port>] [--grafana-port <port>] [--tempo-port <port>] [--otlp-port <port>] [--otel-metrics-port <port>]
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
    "tool": "obs_up",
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
PROM_PORT=""
LOKI_PORT=""
GRAFANA_PORT=""
TEMPO_PORT=""
OTLP_PORT=""
OTEL_METRICS_PORT=""

require_value() {
  if [[ $# -lt 2 || -z "${2:-}" || "${2:0:1}" == "-" ]]; then
    emit_json_error "missing value for $1" "Run bash scripts/obs_up.sh --help to inspect required arguments."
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
    --prom-port)
      require_value "$@"
      PROM_PORT="$2"
      shift 2
      ;;
    --loki-port)
      require_value "$@"
      LOKI_PORT="$2"
      shift 2
      ;;
    --grafana-port)
      require_value "$@"
      GRAFANA_PORT="$2"
      shift 2
      ;;
    --tempo-port)
      require_value "$@"
      TEMPO_PORT="$2"
      shift 2
      ;;
    --otlp-port)
      require_value "$@"
      OTLP_PORT="$2"
      shift 2
      ;;
    --otel-metrics-port)
      require_value "$@"
      OTEL_METRICS_PORT="$2"
      shift 2
      ;;
    *)
      emit_json_error "unknown argument: $1" "Run bash scripts/obs_up.sh --help to inspect supported arguments."
      exit 1
      ;;
  esac
done

if [[ -z "$TASK" ]]; then
  TASK="default"
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE="$ROOT/.harness/observability/docker-compose.yml"
STATE_DIR="$ROOT/.codex/state/obs"
ARTIFACT_DIR="$ROOT/.codex/artifacts/obs"
STATE_FILE="$STATE_DIR/$TASK.json"

mkdir -p "$STATE_DIR" "$ARTIFACT_DIR"

if [[ -f "$STATE_FILE" ]]; then
  cat "$STATE_FILE"
  exit 0
fi

if [[ -z "$PROM_PORT" ]]; then
  PROM_PORT="$(python3 "$ROOT/scripts/find_free_port.py" --start 19090 --end 19190)"
fi
if [[ -z "$LOKI_PORT" ]]; then
  LOKI_PORT="$(python3 "$ROOT/scripts/find_free_port.py" --start 13100 --end 13199)"
fi
if [[ -z "$GRAFANA_PORT" ]]; then
  GRAFANA_PORT="$(python3 "$ROOT/scripts/find_free_port.py" --start 13001 --end 13099)"
fi
if [[ -z "$TEMPO_PORT" ]]; then
  TEMPO_PORT="$(python3 "$ROOT/scripts/find_free_port.py" --start 13200 --end 13299)"
fi
if [[ -z "$OTLP_PORT" ]]; then
  OTLP_PORT="$(python3 "$ROOT/scripts/find_free_port.py" --start 14317 --end 14399)"
fi
if [[ -z "$OTEL_METRICS_PORT" ]]; then
  OTEL_METRICS_PORT="$(python3 "$ROOT/scripts/find_free_port.py" --start 19464 --end 19564)"
fi

PROJECT_NAME="obs_$(echo "$TASK" | tr -cs '[:alnum:]' '_' | tr '[:upper:]' '[:lower:]')"

export PROM_PORT
export LOKI_PORT
export GRAFANA_PORT
export TEMPO_PORT
export OTLP_GRPC_PORT="$OTLP_PORT"
export OTEL_METRICS_PORT
export REPO_ROOT="$ROOT"

if ! command -v docker >/dev/null 2>&1; then
  emit_json_error \
    "docker command not found" \
    "Install Docker Desktop (or Docker Engine + Compose plugin), then re-run: bash scripts/obs_up.sh --task $TASK"
  exit 2
fi

if ! docker compose version >/dev/null 2>&1; then
  emit_json_error \
    "docker compose plugin not available" \
    "Install the Docker Compose v2 plugin, then re-run: bash scripts/obs_up.sh --task $TASK"
  exit 2
fi

if ! docker info >/dev/null 2>&1; then
  emit_json_error \
    "docker daemon is not reachable" \
    "Start Docker Desktop (or the Docker daemon service), verify 'docker info' succeeds, then re-run obs_up."
  exit 2
fi

if ! compose_output="$(docker compose -p "$PROJECT_NAME" -f "$COMPOSE" up -d 2>&1)"; then
  emit_json_error \
    "docker compose up failed" \
    "Inspect container logs with 'docker compose -p $PROJECT_NAME -f $COMPOSE logs' and fix the failing service." \
    "$compose_output"
  exit 1
fi

cat >"$STATE_FILE" <<JSON
{
  "task": "$TASK",
  "project": "$PROJECT_NAME",
  "ports": {
    "prometheus": $PROM_PORT,
    "loki": $LOKI_PORT,
    "grafana": $GRAFANA_PORT,
    "tempo": $TEMPO_PORT,
    "otlp_grpc": $OTLP_PORT,
    "otel_metrics": $OTEL_METRICS_PORT
  },
  "endpoints": {
    "prometheus": "http://127.0.0.1:$PROM_PORT",
    "loki": "http://127.0.0.1:$LOKI_PORT",
    "grafana": "http://127.0.0.1:$GRAFANA_PORT",
    "tempo": "http://127.0.0.1:$TEMPO_PORT",
    "otlp_grpc": "http://127.0.0.1:$OTLP_PORT",
    "otel_metrics": "http://127.0.0.1:$OTEL_METRICS_PORT/metrics"
  }
}
JSON

cat "$STATE_FILE"
