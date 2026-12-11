#!/usr/bin/env sh
set -eu
: "${TEST_DATABASE_URL:?Set TEST_DATABASE_URL to a disposable database ending in _test}"
cd "$(dirname "$0")/../backend"
.venv/bin/python -m tests.seed_browser
export DATABASE_URL="$TEST_DATABASE_URL"
cd ../frontend
CI=1 npm run test:e2e
