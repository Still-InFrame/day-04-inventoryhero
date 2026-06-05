#!/usr/bin/env bash
# Boot the InventoryHero scanner: venv + deps + Chromium + uvicorn (localhost:8000).
# Idempotent — safe to re-run; skips installs once the venv is set up.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "Creating virtualenv..."
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

if [ ! -f .venv/.deps-installed ]; then
  echo "Installing Python dependencies..."
  pip install --quiet --upgrade pip
  pip install --quiet -r requirements.txt
  echo "Installing Chromium for Playwright..."
  python -m playwright install chromium
  touch .venv/.deps-installed
fi

echo "Starting scanner on http://localhost:8000  (SCANNER_HEADLESS=${SCANNER_HEADLESS:-true})"
exec uvicorn main:app --reload --port 8000
