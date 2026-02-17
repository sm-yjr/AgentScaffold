#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "usage: create_worktree.sh <path> <branch>"
  exit 1
fi

TARGET_PATH="$1"
BRANCH_NAME="$2"

git worktree add "$TARGET_PATH" -b "$BRANCH_NAME"
echo "[OK] Created worktree at $TARGET_PATH on branch $BRANCH_NAME"
