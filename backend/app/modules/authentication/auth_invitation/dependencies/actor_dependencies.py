from typing import Annotated

from fastapi import Depends

from app.modules.authentication.auth_invitation.services.implementations import InvitationService
from app.modules.authentication.auth_invitation.services.interfaces import IInvitationService
from app.modules.authentication.auth_shared.dependencies.providers import (
    AuditDep,
    ClockDep,
    GrantsDep,
    RepositoryDep,
)


def get_invitation_service(
    repo: RepositoryDep, grants: GrantsDep, clock: ClockDep, audit: AuditDep
) -> IInvitationService:
    return InvitationService(repo, grants, clock, audit)


InvitationDep = Annotated[IInvitationService, Depends(get_invitation_service)]
