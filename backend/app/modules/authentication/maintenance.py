"""Explicit session/security cleanup. Does not delete append-only authentication audit history."""

from app.infrastructure.database.session import SessionLocal, settings
from app.infrastructure.security.primitives import SystemClock
from app.infrastructure.security.repository import SqlAuthenticationRepository


def main():
    with SessionLocal.begin() as db:
        deleted = SqlAuthenticationRepository(db).cleanup(
            SystemClock().now(), settings.security_retention_days
        )
    print(f"Expired/revoked sessions removed: {deleted}")


if __name__ == "__main__":
    main()
