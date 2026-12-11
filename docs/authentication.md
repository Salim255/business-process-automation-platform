# Authentication

```mermaid
sequenceDiagram
  participant UI as Angular
  participant API as FastAPI
  participant DB as PostgreSQL
  UI->>API: Email, password, remember flag
  API->>DB: Lock user, check lockout and Argon2id hash
  API->>DB: Store SHA-256 session and CSRF hashes + expiration
  API-->>UI: HttpOnly session cookie, readable CSRF cookie
  UI->>API: Cookie + X-CSRF-Token + organization selection
  API->>DB: Verify session, active user and membership permissions
  API-->>UI: Authorized result
```

Passwords use Argon2id. Tokens use `secrets.token_urlsafe` and are never stored raw in PostgreSQL. Session cookies are HttpOnly and SameSite=Lax. Secure is mandatory when `APP_ENV=production`. The readable CSRF cookie is not an authentication credential; state-changing authenticated endpoints require its token in a header and compare its hash with the session record. Tokens never enter localStorage.

`remember=false` creates a browser session cookie; `remember=true` adds a cookie lifetime. Both have the same server-side configured expiration (default eight hours). Sessions have absolute expiration, not sliding renewal. Changing passwords deletes all sessions. Logout deletes the current session. Every protected request also checks active account status.

Five failed logins lock an account for 15 minutes. A per-IP sliding window allows at most 20 attempts per minute, including unknown accounts; comparison uses a dummy hash for unknown users. The IP limiter is process-local, so run **one API worker** in V0.1. Account throttling is persisted and survives process restarts. Configure trusted proxy handling deliberately if deploying behind a reverse proxy.

Initial roles: administrator, designer, manager, employee, finance, auditor. All members can create their own requests and act on tasks explicitly assigned to them. Manager or finance titles alone do not authorize another person's task. Administrator/designer can publish definitions. Administrator manages organization structure and accounts. Administrator/auditor can view organization-wide requests and audit; managers can see their department workload, while employees see their own requests and assigned tasks.

Users have multiple organization membership rows. The organization selector reloads authorization context. Creating another organization makes its creator administrator in that new membership. Existing-user cross-organization provisioning is currently an operator task; account activation for multi-organization users is intentionally rejected by tenant administrators because activation is global.

Public signup, external identity providers, password reset mail and external SMTP are outside V0.1. Bootstrap is development-only and prompts for local credentials.
