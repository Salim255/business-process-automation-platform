from typing import Annotated

from fastapi import Depends

from app.modules.authentication.auth_logout.services.implementations import LogoutService
from app.modules.authentication.auth_logout.services.interfaces import ILogoutService
from app.modules.authentication.auth_session.dependencies.actor_dependencies import (
    SessionServiceDep,
)
from app.modules.authentication.auth_shared.dependencies.providers import (
    AuditDep,
    ClockDep,
    RepositoryDep,
)


def get_logout_service(
    repo: RepositoryDep, sessions: SessionServiceDep, clock: ClockDep, audit: AuditDep
) -> ILogoutService:
    return LogoutService(repo, sessions, clock, audit)


LogoutDep = Annotated[ILogoutService, Depends(get_logout_service)]
