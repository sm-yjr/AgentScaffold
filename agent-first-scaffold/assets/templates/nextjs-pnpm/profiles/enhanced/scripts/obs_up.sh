#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--help" ]]; then
  echo "usage: obs_up.sh"
  exit 0
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE="$ROOT/.harness/observability/docker-compose.yml"

mkdir -p "$ROOT/.codex/artifacts/obs"

docker compose -f "$COMPOSE" up -d

echo "[OK] observability stack started"
