from typing import Annotated

from fastapi import Depends

from app.infrastructure.database.session import settings
from app.modules.authentication.auth_password.services.implementations import (
    PasswordChangeService,
    PasswordPolicy,
)
from app.modules.authentication.auth_password.services.interfaces import (
    IPasswordChangeService,
    IPasswordPolicyService,
)
from app.modules.authentication.auth_shared.dependencies.providers import (
    AuditDep,
    ClockDep,
    HasherDep,
    RepositoryDep,
)


def get_password_policy() -> IPasswordPolicyService:
    return PasswordPolicy()


PasswordPolicyDep = Annotated[IPasswordPolicyService, Depends(get_password_policy)]


def get_password_change(
    repo: RepositoryDep,
    hasher: HasherDep,
    policy: PasswordPolicyDep,
    clock: ClockDep,
    audit: AuditDep,
) -> IPasswordChangeService:
    return PasswordChangeService(repo, hasher, policy, clock, audit, settings.recent_auth_seconds)


PasswordChangeDep = Annotated[IPasswordChangeService, Depends(get_password_change)]
