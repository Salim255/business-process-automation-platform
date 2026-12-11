from typing import Annotated

from fastapi import Depends

from app.modules.authentication.auth_password.dependencies.actor_dependencies import (
    PasswordPolicyDep,
)
from app.modules.authentication.auth_security.dependencies.actor_dependencies import PolicyDep
from app.modules.authentication.auth_shared.dependencies.providers import (
    AuditDep,
    GrantsDep,
    HasherDep,
    RepositoryDep,
)
from app.modules.authentication.auth_signup.services.implementations import RegistrationService
from app.modules.authentication.auth_signup.services.interfaces import IRegistrationService


def get_signup_service(
    repo: RepositoryDep,
    grants: GrantsDep,
    passwords: PasswordPolicyDep,
    hasher: HasherDep,
    policy: PolicyDep,
    audit: AuditDep,
) -> IRegistrationService:
    return RegistrationService(repo, grants, passwords, hasher, policy, audit)


SignupDep = Annotated[IRegistrationService, Depends(get_signup_service)]
