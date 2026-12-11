#!/usr/bin/env sh
set -eu
python3 --version
node --version
npm --version
psql --version
pg_isready || true
printf '\nRequired: Python 3.12+, Node 22.12+, PostgreSQL 14+.\nNo Redis or external services required.\n'
