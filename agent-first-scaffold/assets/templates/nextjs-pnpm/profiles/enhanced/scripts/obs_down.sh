#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--help" ]]; then
  echo "usage: obs_down.sh"
  exit 0
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE="$ROOT/.harness/observability/docker-compose.yml"

docker compose -f "$COMPOSE" down -v

echo "[OK] observability stack stopped"
