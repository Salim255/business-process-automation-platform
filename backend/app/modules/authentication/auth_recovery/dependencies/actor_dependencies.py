from typing import Annotated

from fastapi import Depends

from app.modules.authentication.auth_recovery.services.implementations import RecoveryCodeService
from app.modules.authentication.auth_recovery.services.interfaces import IRecoveryCodeService
from app.modules.authentication.auth_shared.dependencies.providers import (
    AuditDep,
    ClockDep,
    RepositoryDep,
    TokenDep,
)


def get_recovery_service(
    repo: RepositoryDep, clock: ClockDep, tokens: TokenDep, audit: AuditDep
) -> IRecoveryCodeService:
    return RecoveryCodeService(repo, clock, tokens, tokens, audit)


RecoveryDep = Annotated[IRecoveryCodeService, Depends(get_recovery_service)]
