# Flowline — Business Process & Workflow Automation

A local, PostgreSQL-backed Angular/FastAPI application for purchase approvals. Employees submit requests, department managers decide, and each transaction records tasks, notifications, audit records, and execution events. No purchases, payments, external email, or third-party APIs run.

## Run locally

Requires Python 3.12+, Node 22.12+, and PostgreSQL 14+. Use a prepared pip/npm mirror or caches for an offline installation. Redis and containers are unnecessary.

Start your existing PostgreSQL service using your installation's normal command. **Do not run initdb against an existing cluster.** As a database operator, create a dedicated role and database:

```sh
createuser --pwprompt bpa
createdb --owner=bpa bpa
createdb --owner=bpa bpa_test
cp .env.example .env
```

Set `DATABASE_URL` in `.env` to your PostgreSQL connection URL, including your locally chosen password. URL-encode special password characters. Then:

```sh
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install -e './backend[test]'
cd backend
.venv/bin/alembic upgrade head
.venv/bin/python -m app.bootstrap
cd ../frontend
npm ci
cd ..
./scripts/backend.sh
```

In a second terminal:

```sh
./scripts/frontend.sh
```

Open **http://127.0.0.1:4203**. Bootstrap prompts for administrator credentials; no default development credentials exist. API documentation: **http://127.0.0.1:8003/docs**. Keep the application behind one same-origin HTTPS endpoint outside local development and set `APP_ENV=production` and `COOKIE_SECURE=true`.

The scripts bind to loopback and use ports 8003/4203. To override them, invoke Uvicorn/Angular directly. Configuration examples are documented in [development setup](docs/development-setup.md).

## Implemented

- Argon2id passwords; hashed opaque cookie sessions, expiration, logout, password changes, CSRF, account and IP login throttling.
- Organization membership and organization-scoped roles; user activation and role administration.
- Departments, parent hierarchy, manager assignment, department membership, teams, and reporting relationships with cycle/tenant checks.
- Configurable fields and dynamic reactive forms; versioned, immutable published form/workflow definitions.
- A deliberately fixed **Start → Department manager approval → End** purchase flow with exact decimal amounts.
- Draft editing with optimistic versions; submission/cancellation rules; manager inbox; approve/reject with transaction locks and one-decision constraints.
- Persistent in-app notifications, role-scoped dashboard queries, audit log, and real execution timelines.
- Responsive standalone Angular features with light/dark themes and lazy routes.

## Repository

```text
backend/app/
  api/                         HTTP validation, dependencies and endpoints
  core/                        configuration and business errors
  modules/authentication/      session/password use cases
  modules/organizations/       ownership and hierarchy rules
  modules/definitions/         schemas, validation and publication
  modules/requests/            fixed approval use cases and state rules
  infrastructure/database/     SQLAlchemy mappings and unit of work
  engine/                      future framework-independent ports only
backend/migrations/            explicit Alembic revisions
backend/tests/                 domain and PostgreSQL integration tests
frontend/src/app/
  core/                        HTTP client, session state and guards
  shared/                      icons, statuses, timeline, pagination, dynamic forms
  layouts/                     authenticated workspace shell
  features/                    lazy standalone screens
frontend/tests/                real Chrome acceptance scenario
scripts/                       local environment/startup helpers
docs/                          domain, API, architecture and operating guides
```

## Verification

Final validation: **31 backend tests and 2 Chrome tests passed**, production build/lint/format checks passed, and a real API process restart preserved sessions and business records. All three migrations are applied to the isolated development database at `20261211_definition_links`, with no schema drift.

See [testing](docs/testing.md) for executable commands and [validation record](docs/validation.md) for actual results. Tests require a **separate database whose name ends in `_test`**; integration fixtures truncate only that database. Do not point browser acceptance tests at a development database.

## Current limits

The only executable process is the fixed manager purchase approval. Finance/auditor roles do not imply approval authority. There is no reassignment, delegation, advanced scheduling, parallel execution, conditional engine, retry engine, or durable worker. Multi-organization users can switch existing memberships; administrators can create another workspace for themselves. Adding an existing user to another workspace is an operator task at present. Lists have bounded pages; department/team pickers are intended for small initial organizations. In-app notifications are transactional; email transport is an interface only. See [future engine boundaries](docs/future-engine-boundaries.md).

This host verified the application on **macOS, Python 3.14.4, Node 22.23.4, PostgreSQL 17**, rather than the specified Linux/Python 3.12 environment. Linux/Python 3.12 verification remains required before that deployment. There are no external fonts or runtime CDN assets.
