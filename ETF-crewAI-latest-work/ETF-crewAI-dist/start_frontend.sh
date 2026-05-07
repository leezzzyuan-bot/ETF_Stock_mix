#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRONTEND_DIR="$PROJECT_DIR/frontend"
cd "$FRONTEND_DIR"

if [ ! -d "node_modules" ]; then
  npm install
fi

export NEXT_PUBLIC_API_URL="${NEXT_PUBLIC_API_URL:-http://localhost:8000}"
exec npm run dev -- --hostname 0.0.0.0 --port "${PORT:-3000}"
