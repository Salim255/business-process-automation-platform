from typing import Annotated

from fastapi import Depends

from app.modules.authentication.auth_mfa.dependencies.actor_dependencies import MfaDep
from app.modules.authentication.auth_recovery.dependencies.actor_dependencies import RecoveryDep
from app.modules.authentication.auth_security.dependencies.actor_dependencies import PolicyDep
from app.modules.authentication.auth_session.dependencies.actor_dependencies import (
    SessionServiceDep,
)
from app.modules.authentication.auth_shared.dependencies.providers import (
    AuditDep,
    ClockDep,
    HasherDep,
    RepositoryDep,
    TokenDep,
)
from app.modules.authentication.authentication_facade import AuthenticationFacade


def get_facade(
    repo: RepositoryDep,
    sessions: SessionServiceDep,
    mfa: MfaDep,
    recovery: RecoveryDep,
    policy: PolicyDep,
    hasher: HasherDep,
    clock: ClockDep,
    hashes: TokenDep,
    audit: AuditDep,
) -> AuthenticationFacade:
    return AuthenticationFacade(repo, sessions, mfa, recovery, policy, hasher, clock, hashes, audit)


FacadeDep = Annotated[AuthenticationFacade, Depends(get_facade)]
