#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

echo "[1/3] Preparing test database..."

uv run --env-file .env alembic \
    -x environment=test upgrade head

echo "[2/3] Checking migration consistency..."

uv run --env-file .env alembic \
    -x environment=test check

echo "[3/3] Running database integration tests..."

PYTHONPATH=src uv run --env-file .env \
    pytest tests/integration/database "$@"

echo "Database testing completed successfully."