#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
usage: obs_up.sh [--task <task>] [--prom-port <port>] [--loki-port <port>] [--grafana-port <port>] [--tempo-port <port>] [--otlp-port <port>]
USAGE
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

while [[ $# -gt 0 ]]; do
  case "$1" in
    --task)
      TASK="$2"
      shift 2
      ;;
    --prom-port)
      PROM_PORT="$2"
      shift 2
      ;;
    --loki-port)
      LOKI_PORT="$2"
      shift 2
      ;;
    --grafana-port)
      GRAFANA_PORT="$2"
      shift 2
      ;;
    --tempo-port)
      TEMPO_PORT="$2"
      shift 2
      ;;
    --otlp-port)
      OTLP_PORT="$2"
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

PROJECT_NAME="obs_$(echo "$TASK" | tr -cs '[:alnum:]' '_' | tr '[:upper:]' '[:lower:]')"

export PROM_PORT
export LOKI_PORT
export GRAFANA_PORT
export TEMPO_PORT
export OTLP_GRPC_PORT="$OTLP_PORT"

docker compose -p "$PROJECT_NAME" -f "$COMPOSE" up -d

cat >"$STATE_FILE" <<JSON
{
  "task": "$TASK",
  "project": "$PROJECT_NAME",
  "ports": {
    "prometheus": $PROM_PORT,
    "loki": $LOKI_PORT,
    "grafana": $GRAFANA_PORT,
    "tempo": $TEMPO_PORT,
    "otlp_grpc": $OTLP_PORT
  }
}
JSON

cat "$STATE_FILE"
