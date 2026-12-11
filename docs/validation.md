# Validation record

Validated on 11 December 2026 using macOS, Python 3.14.4, Node 22.23.4, PostgreSQL 17, and locally installed Google Chrome. The requested Linux/Python 3.12 target was not available and has not been claimed tested.

## Final executed checks

| Check | Actual result |
| --- | --- |
| Editable install `pip install -e './backend[test]'` | Passed; package built and installed |
| Ruff check | Passed |
| Ruff format check | Passed, 41 files already formatted |
| PostgreSQL backend suite | **31 passed** in 6.84 seconds |
| Prettier check | Passed |
| Angular production build | Passed; initial bundle 307.54 kB raw / 82.62 kB estimated transfer |
| Real Chrome acceptance tests | **2 passed** (including real server startup) |
| Actual API process restart | Passed; session, two requests including task/decision details, two executions/events and notifications preserved |
| Development migration head | `20261211_definition_links` |
| Alembic schema drift check | `No new upgrade operations detected.` |
| npm audit after patched dependencies | **0 vulnerabilities** reported during installation |

The final sequential command was:

```sh
PATH=/Users/salimhassanmohamed/.nvm/versions/node/v22.23.4/bin:$PATH \
TEST_DATABASE_URL='postgresql+psycopg://bpa@/bpa_test?host=/private/tmp&port=5543' \
NG_BUILD_MAX_WORKERS=2 ./scripts/verify-all.sh
```

This path is specific to the validation host. On the target Linux host, select Node 22 on PATH and substitute the dedicated test connection URL. No existing PostgreSQL cluster was overwritten. The isolated development and test databases are `bpa` and `bpa_test`, owned by a dedicated non-superuser role in a new temporary PostgreSQL cluster. Development business tables remain empty; normal setup requires the interactive bootstrap command.

The backend suite emits one upstream Starlette warning that its HTTPX TestClient adapter is deprecated in favor of HTTPX2. All assertions pass. The browser runner emits harmless terminal-color and disabled-prebundling notices. No test result was inferred from a scaffold or mock API.

## Acceptance coverage

The first Chrome test logs in as the bootstrapped administrator and creates the engineering department, manager and employee accounts, department membership and reporting relationship, purchase form and published workflow. It logs in as the employee, submits a EUR 1,200 laptop request, checks under-review state and assignment history, logs in as manager, decides, and checks completed state. It then verifies employee notifications, persisted timeline, duplicate decision rejection and dashboard totals. It repeats with a rejected outcome and a required reason.

The second Chrome test verifies login errors, restoration after reload, persisted dark-theme preferences and mobile navigation, including a no-horizontal-page-overflow assertion. The browser runner uses a real FastAPI server and PostgreSQL, with no route interception or mock authentication.

The independent restart script terminates the first Uvicorn process, starts another, and uses the original session cookie without signing in again. It compares request detail payloads (including task assignments and decisions), workflow histories and notifications before/after restart.

Screenshots are generated at:

- `frontend/test-results/dashboard-desktop.png`
- `frontend/test-results/dashboard-mobile.png`
- `frontend/test-results/dashboard-dark-mobile.png`

They were inspected visually. Test reports and screenshots remain ignored build artifacts. Re-run acceptance to regenerate them.

## Scope and known limitations

- Linux/Python 3.12 verification remains required before that deployment. Python syntax targets 3.12+, but this host exercised 3.14.
- Offline installation requires preloaded mirrors/caches; dependencies are not vendored. Runtime assets, including API documentation, need no internet.
- Run one API worker: per-account login protection is persistent, while IP throttling is process-local.
- The fixed department-manager approval is the only executable template. There is no general engine, reassignment, delegation, durable worker, timer, retry, branch, parallel execution, simulation or real-time subscription.
- Administrators can create additional organizations and switch memberships. Existing-user cross-organization provisioning and global activation of multi-organization accounts remain operator tasks.
- Administration/editor pickers currently load a bounded initial page and target small initial organizations; request/task and record screens have pagination. A large-organization searchable lookup layer is future work.
- Notification preference entities and a transport protocol are prepared; only transactional in-app delivery is implemented. Email and other external transports are absent.
- Tenant isolation is application-enforced and tested, without PostgreSQL row-level security. Production operations still require HTTPS, role separation, backups and normal host administration.
