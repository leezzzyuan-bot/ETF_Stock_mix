#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

if [ -d ".venv" ]; then
  # shellcheck disable=SC1091
  source ".venv/bin/activate"
elif [ -d "venv" ]; then
  # shellcheck disable=SC1091
  source "venv/bin/activate"
else
  echo "No virtual environment found. Create one first:"
  echo "  cd \"$PROJECT_DIR\""
  echo "  python3 -m venv .venv"
  echo "  source .venv/bin/activate"
  echo "  pip install -r requirements.txt"
  exit 1
fi

export PYTHONPATH="$PROJECT_DIR/etf_dashboard:$PROJECT_DIR${PYTHONPATH:+:$PYTHONPATH}"
cd "$PROJECT_DIR/etf_dashboard"
exec streamlit run "🏠_首页.py" --server.port "${PORT:-8501}" --server.headless true
