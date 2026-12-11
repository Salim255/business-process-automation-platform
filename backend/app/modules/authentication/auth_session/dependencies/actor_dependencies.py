import hmac
from typing import Annotated

from fastapi import Depends, Request

from app.core.errors import require
from app.infrastructure.database.session import settings
from app.modules.authentication.auth_session.services.implementations import SessionService
from app.modules.authentication.auth_session.services.interfaces import ISessionService
from app.modules.authentication.auth_shared.dependencies.providers import (
    AuditDep,
    ClockDep,
    RepositoryDep,
    TokenDep,
)
from app.modules.authentication.auth_shared.types.records import Identity


def get_session_service(
    repo: RepositoryDep, clock: ClockDep, tokens: TokenDep, audit: AuditDep
) -> ISessionService:
    return SessionService(
        repo,
        clock,
        tokens,
        tokens,
        audit,
        settings.session_ttl_seconds,
        settings.remember_ttl_seconds,
        settings.session_idle_seconds,
    )


SessionServiceDep = Annotated[ISessionService, Depends(get_session_service)]


def identity(request: Request, sessions: SessionServiceDep, hashes: TokenDep) -> Identity:
    account, session = sessions.validate(request.cookies.get("bpa_session", ""))
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        csrf = request.headers.get("X-CSRF-Token", "")
        require(
            csrf and hmac.compare_digest(hashes.digest(csrf), session.csrf_hash),
            "CSRF validation failed",
            403,
        )
    return Identity(account, session)


IdentityDep = Annotated[Identity, Depends(identity)]
