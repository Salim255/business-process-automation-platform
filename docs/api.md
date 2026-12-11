# API

Base path: `/api/v1`. FastAPI provides its generated OpenAPI schema at `/openapi.json`. `/docs` renders that schema with a bundled native HTML reference, requiring no CDN or internet access. Cookies are same-origin. Except for login and health, endpoints require an authenticated session. Organization endpoints additionally require `X-Organization-ID`; writes require `X-CSRF-Token`.

| Group | Operations |
| --- | --- |
| `/auth` | `POST /login`, `GET /me`, `POST /logout`, `POST /password`, `PUT /profile` |
| `/organizations` | List current memberships, create workspace; `PUT /current` renames current workspace |
| `/users` | List/create users, `PUT /{member_id}/activation`, `PUT /{member_id}/roles` |
| `/roles` | List built-in roles and permissions |
| `/departments` | List/create/update; `POST /{id}/members`, `DELETE /{id}/members/{member_id}` |
| `/teams` | List/create/rename; `POST /{id}/members`, `DELETE /{id}/members/{member_id}` |
| `/reporting-relationships` | List and `PUT` employee-to-manager relationship |
| `/forms`, `/workflows` | List versions/create definitions; `GET/PUT /{version_id}`; `POST /{version_id}/publish` and `/revise`; `GET /{definition_id}/versions`; `POST /{definition_id}/archive` |
| `/requests` | List/create; `GET/PUT /{id}`; `POST /{id}/submit` and `/cancel` |
| `/tasks` | List own tasks; `GET /{id}`; `POST /{id}/decisions` |
| `/executions` | List authorized instances; `GET /{id}` includes persisted events |
| `/notifications` | List own notifications; `POST /{id}/read` |
| `/dashboard` | Role-scoped counts and recent requests |
| `/audit` | Authorized paginated organization audit log |
| `/health` | Live PostgreSQL connectivity check |

Request/task lists return `{items,total,page,size}` and support `q` and `status`. Other paginated collections return arrays with `page`/`size` query parameters. API maximum page size is 100; defaults vary from 20–50. Department/team lists are small-organization lookup collections. Version detail routes use version UUIDs, not parent definition UUIDs.

Business failures return `{error:{message}}` with 401 (session), 403 (authorization/CSRF), 404 (inaccessible entity), 409 (state/version conflict), 422 (business validation) or 429 (login limiter). Pydantic input errors use the same error envelope, with a non-sensitive `details` array of field paths and validation messages. Raw inputs, including passwords, are excluded. Database uniqueness conflicts return a generic 409 without disclosing internal statements.

A decision body is `{"outcome":"approved","reason":""}` or `{"outcome":"rejected","reason":"Explain the rejection"}`. Repeat decisions return 409 and do not append another decision/event.
