# Database

PostgreSQL 14+ is required. Business identifiers are UUIDs; monetary amounts use `NUMERIC(16,2)`; timestamps use timezone-aware UTC values. JSONB is limited to validated configurable definitions, submitted values, and structured event metadata. Core business relationships are foreign keys.

Apply schema updates from `backend/`:

```sh
.venv/bin/alembic upgrade head
.venv/bin/alembic current
.venv/bin/alembic check
```

Initial revision `5de770666137` creates the relational schema. Revision `20261211_invariants` enforces published version immutability, append-only execution/audit/decision/submission history, request/decision statuses, positive money, and task activity references.

Revision `20261211_definition_links` adds composite activity foreign keys for transition endpoints and freezes published activity/transition projections.

Never use `Base.metadata.create_all()` for normal startup. Startup does not create, truncate or seed tables. Migration execution is an explicit operator action. The bootstrap command creates one organization and account without altering schema or clusters.

Tenant isolation is enforced in application ownership checks. Administrative hierarchy changes lock the organization row; decisions lock the task then request. Database uniqueness prevents duplicate membership, duplicate version numbers, and multiple decisions for one task. Optimistic version numbers protect draft/department edits.

Use a dedicated non-superuser database role in production and a separate migration owner. Exclude credentials and database dumps from Git. PostgreSQL backups and restore drills are operator responsibilities. History triggers reject mutation but cannot defend against a database owner intentionally disabling them.
