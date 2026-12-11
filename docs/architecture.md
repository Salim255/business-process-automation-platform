# Architecture

Flowline is a modular monolith. Angular presents information; FastAPI checks HTTP inputs and identity; application services coordinate one SQLAlchemy transaction; domain functions validate form structures, state transitions and decisions. PostgreSQL owns all authoritative state. The API dependency commits once on successful completion and rolls back on errors. Failed login counters are explicitly committed before returning authentication errors.

```mermaid
flowchart LR
  Browser[Angular standalone UI] -->|same-origin cookie + CSRF| API[FastAPI routers]
  API --> Services[Application services]
  Services --> Domain[Business invariants]
  Services --> DB[SQLAlchemy unit of work]
  DB --> PG[(PostgreSQL)]
  Future[Future independent worker] -.-> Ports[Framework-independent engine ports]
  Ports -.-> Services
```

The fixed approval service is isolated in `modules/requests/service.py`. It does not interpret arbitrary workflow graphs. Published workflow versions are configuration references and immutable execution evidence. Additional graphs can be represented as drafts, but cannot be published executable in V0.1.

The current infrastructure uses synchronous SQLAlchemy sessions and synchronous FastAPI handlers, which run through FastAPI's thread pool. This avoids blocking an AsyncIO event loop with database work. No async driver, background queue, or Redis is needed. A future worker will have its own transaction boundary.

Architectural decisions:

1. PostgreSQL only; no SQLite fallback, because row locking, JSONB, constraints and triggers are integral to this release.
2. Opaque cookie sessions instead of JWTs. Database revocation and account deactivation take effect immediately.
3. Organization selected through `X-Organization-ID`; every request validates the authenticated user's membership. The header alone grants no authority.
4. Approval tasks are individually locked with `FOR UPDATE`; decisions additionally have a unique task constraint. Cancellation follows the same task-before-request lock order.
5. Published JSONB definitions cannot be updated/deleted, and history cannot be updated/deleted through the application or ordinary SQL. Database-owner maintenance privileges are operationally separate.
6. Native CSS, local SVG icons and CSS charts avoid CDN dependencies. Chart counts come from persisted records.

The initial version keeps repositories as explicit SQLAlchemy queries in application services and HTTP read projections. Larger modules can introduce repository ports as use cases expand; domain code does not import persistence. The engine ports import only the Python standard library.
