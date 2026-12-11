from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.modules.authentication.auth_login.services.implementations import (
    CredentialVerifier,
    LoginService,
)
from app.modules.authentication.auth_login.services.interfaces import (
    ICredentialVerifier,
    ILoginService,
)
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
    get_hasher,
    get_tokens,
)


@lru_cache
def dummy_hash():
    return get_hasher().hash(get_tokens().generate())


def get_verifier(hasher: HasherDep) -> ICredentialVerifier:
    return CredentialVerifier(hasher, dummy_hash())


VerifierDep = Annotated[ICredentialVerifier, Depends(get_verifier)]


def get_login_service(
    repo: RepositoryDep,
    verifier: VerifierDep,
    policy: PolicyDep,
    sessions: SessionServiceDep,
    clock: ClockDep,
    tokens: TokenDep,
    audit: AuditDep,
) -> ILoginService:
    return LoginService(repo, verifier, policy, sessions, clock, tokens, tokens, audit)


LoginServiceDep = Annotated[ILoginService, Depends(get_login_service)]
