from typing import Annotated

from fastapi import Depends

from app.modules.authentication.auth_password.dependencies.actor_dependencies import (
    PasswordPolicyDep,
)
from app.modules.authentication.auth_password_reset.services.implementations import (
    PasswordResetService,
)
from app.modules.authentication.auth_password_reset.services.interfaces import IPasswordResetService
from app.modules.authentication.auth_security.dependencies.actor_dependencies import PolicyDep
from app.modules.authentication.auth_shared.dependencies.providers import (
    AuditDep,
    ClockDep,
    GrantsDep,
    HasherDep,
    RepositoryDep,
)


def get_password_reset_service(
    repo: RepositoryDep,
    grants: GrantsDep,
    policy: PolicyDep,
    passwords: PasswordPolicyDep,
    hasher: HasherDep,
    clock: ClockDep,
    audit: AuditDep,
) -> IPasswordResetService:
    return PasswordResetService(repo, grants, policy, passwords, hasher, clock, audit)


PasswordResetDep = Annotated[IPasswordResetService, Depends(get_password_reset_service)]
