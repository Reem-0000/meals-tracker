#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ ! -f "$ROOT_DIR/.env" ]]; then
  cp "$ROOT_DIR/.env.example" "$ROOT_DIR/.env"
  echo "Created .env from .env.example (update JWT_SECRET before exposing publicly)."
fi

echo "Building frontend PWA..."
(cd "$ROOT_DIR/frontend" && npm install --no-audit --no-fund && npm run build)

echo "Starting Meals Tracker backend on http://0.0.0.0:8000 ..."
cd "$ROOT_DIR/backend"
if [[ ! -d ".venv" ]]; then
  uv venv
  uv pip install -e ".[dev]"
fi
exec .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
