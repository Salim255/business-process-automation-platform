# Testing

Run all commands from the documented working directory. No test should touch the development database. The test URL database name must end in `_test`. Integration tests and browser setup **truncate its business tables**; use only disposable synthetic data.

## Backend

```sh
cd backend
export TEST_DATABASE_URL='postgresql+psycopg://bpa:YOUR_TEST_PASSWORD@127.0.0.1:5432/bpa_test'
.venv/bin/pytest -q
.venv/bin/ruff check app tests
.venv/bin/ruff format --check app tests migrations
```

Fixtures apply Alembic migrations and reset only the explicit test database. Domain tests can run alone without database access:

```sh
.venv/bin/pytest tests/test_domain.py -q
```

Coverage includes both purchase outcomes, persisted task assignment and timeline, duplicate/concurrent conflicting decisions, missing manager, self-approval, unauthorized managers, cross-tenant access, published immutability, draft versions, cancellation, login failures, rate limiting, logout, disabled accounts, session expiration, CSRF, password changes, hierarchy cycles and multi-organization isolation.

## Browser acceptance

Close other servers on ports 8003/4203 first, so Playwright cannot accidentally reuse a server connected to another database. Prepare the separate test database and synthetic administrator:

```sh
cd backend
export TEST_DATABASE_URL='postgresql+psycopg://bpa:YOUR_TEST_PASSWORD@127.0.0.1:5432/bpa_test'
.venv/bin/python -m tests.seed_browser
export DATABASE_URL="$TEST_DATABASE_URL"
cd ../frontend
CI=1 npm run test:e2e
```

Playwright launches FastAPI, Angular and locally installed Chrome (`channel: chrome`). No browser download is needed. The test provisions the manager, employee, department, reporting relationship, form and workflow through the UI, then submits EUR 1,200 requests and exercises approval/rejection, duplicate protection, notifications and timeline views. It captures desktop/mobile dashboard screenshots. Test credentials in the fixture are synthetic and are never seeded in normal startup. Run backend and browser suites sequentially because both reset the same dedicated test database.

```sh
npm run build
npm exec prettier -- --check src tests playwright.config.ts
```

The integration persistence assertion creates fresh application/database sessions. A separate process-restart check is recorded in `docs/validation.md`; a new TestClient alone is not claimed to be a process restart.

After the browser acceptance scenario, verify actual process restart persistence:

```sh
cd backend
.venv/bin/python ../scripts/verify_restart.py
```

This uses the exported `TEST_DATABASE_URL`, starts two successive API processes on port 8013, and checks that the same session and complete request/notification/execution records remain available. It does not truncate data.
