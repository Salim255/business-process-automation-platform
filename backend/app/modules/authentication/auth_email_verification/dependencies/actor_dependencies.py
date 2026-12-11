from typing import Annotated

from fastapi import Depends

from app.modules.authentication.auth_email_verification.services.implementations import (
    EmailVerificationService,
)
from app.modules.authentication.auth_email_verification.services.interfaces import (
    IEmailVerificationService,
)
from app.modules.authentication.auth_security.dependencies.actor_dependencies import PolicyDep
from app.modules.authentication.auth_shared.dependencies.providers import (
    AuditDep,
    ClockDep,
    GrantsDep,
    RepositoryDep,
)


def get_email_verification_service(
    repo: RepositoryDep, grants: GrantsDep, policy: PolicyDep, clock: ClockDep, audit: AuditDep
) -> IEmailVerificationService:
    return EmailVerificationService(repo, grants, policy, clock, audit)


EmailVerificationDep = Annotated[IEmailVerificationService, Depends(get_email_verification_service)]
