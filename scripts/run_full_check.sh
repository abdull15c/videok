#!/usr/bin/env bash
set -euo pipefail

echo "[1/4] Python compile check"
python3 -m compileall backend pipeline workers tests

echo "[2/4] Unit + integration tests"
pytest -q tests/unit tests/integration

echo "[3/4] E2E test (requires running stack + ffmpeg)"
pytest -q tests/e2e -m e2e

echo "[4/4] Frontend build check"
cd frontend
npm run build

echo "All checks passed."
