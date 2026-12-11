# Development setup

## Required environment

Python 3.12 or newer; Node 22.12 or newer; PostgreSQL 14 or newer; local Chrome for browser acceptance tests. No Docker, Kubernetes, GPU, apt, Redis, SMTP, external identity provider or runtime online service is required. Run `./scripts/check-environment.sh` before setup.

Install packages from your approved mirror. For pip, use `PIP_INDEX_URL` or a preloaded wheelhouse. For npm, configure the internal registry or copy a complete cache matching `package-lock.json`. An empty offline machine cannot install dependencies without one of these sources.

```sh
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install -e './backend[test]'
cd frontend
npm ci
cd ..
cp .env.example .env
```

`backend/requirements.lock` records the versions exercised on the current macOS/Python 3.14 host. `pyproject.toml` expresses the supported dependency ranges for Python 3.12+. Recreate a lock on the target Linux/Python 3.12 mirror if those exact wheels are unavailable, and rerun acceptance tests. Frontend uses a reproducible npm lockfile and compatible Angular 20 patches.

## PostgreSQL

Start the existing cluster using your environment's standard service command. `pg_isready` should report accepting connections. Never initialize over an existing directory. Create dedicated databases without superuser application privileges:

```sh
createuser --pwprompt bpa
createdb --owner=bpa bpa
createdb --owner=bpa bpa_test
```

Set `DATABASE_URL=postgresql+psycopg://bpa:YOUR_LOCAL_PASSWORD@127.0.0.1:5432/bpa` in `.env`. The settings loader reads `../.env` from the backend working directory. Exported variables take precedence. No real credentials belong in `.env.example` or Git.

For an optional **brand-new** user-owned local cluster, first choose a non-existing directory:

```sh
initdb -D /tmp/flowline-new-cluster --encoding=UTF8 --auth-host=scram-sha-256 --auth-local=trust
pg_ctl -D /tmp/flowline-new-cluster -l /tmp/flowline-postgres.log -o '-p 5543 -k /tmp' start
createuser -h /tmp -p 5543 bpa
createdb -h /tmp -p 5543 --owner=bpa bpa
createdb -h /tmp -p 5543 --owner=bpa bpa_test
```

For this socket-only development connection use `postgresql+psycopg://bpa@/bpa?host=/tmp&port=5543`. Local trust applies to local OS users and is **only appropriate for an isolated development/test cluster**. Never reuse this setup as production authentication. Stop only the cluster you own with `pg_ctl -D /tmp/flowline-new-cluster stop`.

## Migrate and start

```sh
cd backend
.venv/bin/alembic upgrade head
.venv/bin/python -m app.bootstrap
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8003
```

In another terminal:

```sh
cd frontend
npm start
```

The Angular proxy sends `/api`, `/docs`, and `/openapi.json` to port 8003. Open `http://127.0.0.1:4203`. A same-origin proxy preserves cookie and CSRF behavior. Ports can be changed explicitly with `uvicorn --port` and `ng serve --port`; update `frontend/proxy.conf.json` when changing the API port. Suggested `APP_HOST`, `APP_PORT` and `FRONTEND_PORT` values document defaults; the startup scripts use explicit arguments rather than implicitly consuming these values.

Production requires an HTTPS reverse proxy serving Angular's `dist/flowline/browser` with SPA history fallback and proxying `/api` to FastAPI. Use one API worker until the IP login limiter is replaced by a shared implementation. Set `APP_ENV=production` and `COOKIE_SECURE=true`; configuration rejects insecure production cookies.

## Current host findings

The starting repository was empty. PATH had Python 3.9.2 and Node 20.19.5. Node 22.23.4 and Python 3.14.4 were available at alternate paths; Python 3.12 was not installed. Existing PostgreSQL clusters were stopped. Validation used a newly created isolated PostgreSQL 17 cluster at `/private/tmp/bpa-postgres` on port 5543, leaving existing clusters untouched. The sandbox required escalation for PostgreSQL shared memory/socket access, dependency downloads, Angular build workers, and local browser/server execution. Linux and Python 3.12 remain unverified on this host.
