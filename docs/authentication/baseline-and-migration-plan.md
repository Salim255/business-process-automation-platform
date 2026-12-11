# Audit and incremental migration plan

Baseline before modifications: 31 backend tests passed in 6.08 seconds against the isolated PostgreSQL test database. Working tree was clean. Python 3.14.4 remains the available local runtime; source targets Python 3.12+. Existing user, membership, role, workflow, request and task records must be preserved.

Findings: Argon2id and SHA-256 opaque-token hashes already exist. Cookie sessions have absolute expiration only. Login IP throttling is process-local; failed account attempts can extend restrictions repeatedly. Authentication HTTP code mixes queries and policies. Identity and tenant authorization share one dependency module. No rotation, persistent security events, MFA, recovery, invitations or local delivery exists. Angular keeps tokens out of browser storage and restores sessions through `/auth/me`; preserve that behavior.

Plan:
1. Add actor contracts, immutable domain DTOs, repository contracts and central registration; keep existing API paths.
2. Add nullable/backfilled session lifecycle columns and new security tables through additive Alembic migrations. Never truncate development data or replace identity tables.
3. Implement password policies, persistent throttles, recent reauthentication, session lifecycle and audit with request-scoped dependencies.
4. Add hashed single-use grants, invitation signup, verification and reset with encrypted local outbox delivery.
5. Add library-backed TOTP, authenticated encryption, short-lived MFA challenges and hashed recovery codes.
6. Separate tenant/role/permission/access policies; preserve workflow state invariants in business services.
7. Integrate Angular public challenge/recovery screens and authenticated account-security screens.
8. Run security, route/override, PostgreSQL, existing workflow and Chrome regression tests; apply migration to the development database only after test validation.

Legacy sessions receive conservative lifecycle timestamps during migration. Existing credentials remain valid; stronger password policy applies when setting a new password. MFA encryption requires an external local key file or environment secret; no key is generated in source code or stored in PostgreSQL.
