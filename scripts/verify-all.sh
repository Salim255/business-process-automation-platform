#!/usr/bin/env sh
set -eu
: "${TEST_DATABASE_URL:?Set TEST_DATABASE_URL to a disposable database ending in _test}"
cd "$(dirname "$0")/../backend"
.venv/bin/ruff check app tests
.venv/bin/ruff format --check app tests migrations
.venv/bin/pytest -q
cd ../frontend
npm exec prettier -- --check src tests playwright.config.ts
npm run build
cd ..
./scripts/test-browser.sh
cd backend
.venv/bin/python ../scripts/verify_restart.py
