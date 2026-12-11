from uuid import UUID

from app.infrastructure.database.models import AuthenticationEvent


class SecurityEventRecorder:
    def __init__(self, db):
        self.db = db

    def record(
        self,
        event_type: str,
        user_id: UUID | None = None,
        organization_id: UUID | None = None,
        **details: str,
    ) -> None:
        # Allowlist values rather than accepting arbitrary request bodies or secrets.
        safe = {
            key: str(value)[:100]
            for key, value in details.items()
            if key in {"reason", "permission", "method"}
        }
        self.db.add(
            AuthenticationEvent(
                user_id=user_id,
                organization_id=organization_id,
                event_type=event_type,
                details=safe,
            )
        )
        self.db.flush()

    def denied(self, user_id, organization_id, permission):
        # Authorization failures survive rollback without committing any caller business changes.
        from sqlalchemy import insert

        with self.db.get_bind().begin() as connection:
            connection.execute(
                insert(AuthenticationEvent).values(
                    user_id=user_id,
                    organization_id=organization_id,
                    event_type="authorization.denied",
                    details={"permission": permission[:100]},
                )
            )
