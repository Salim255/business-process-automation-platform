from typing import Annotated

from fastapi import Depends

from app.core.errors import require
from app.infrastructure.database.session import settings
from app.modules.authentication.auth_security.services.implementations import (
    AuthenticationPolicyService,
)
from app.modules.authentication.auth_security.services.interfaces import (
    IAuthenticationPolicyService,
)
from app.modules.authentication.auth_session.dependencies.actor_dependencies import IdentityDep
from app.modules.authentication.auth_shared.dependencies.providers import (
    AuditDep,
    ClockDep,
    RepositoryDep,
    TokenDep,
)
from app.modules.authentication.auth_shared.types.records import Identity


def get_policy(
    repo: RepositoryDep, clock: ClockDep, tokens: TokenDep, audit: AuditDep
) -> IAuthenticationPolicyService:
    return AuthenticationPolicyService(repo, clock, tokens, audit, settings.recent_auth_seconds)


PolicyDep = Annotated[IAuthenticationPolicyService, Depends(get_policy)]


def require_recent(auth: IdentityDep, policy: PolicyDep, repo: RepositoryDep) -> Identity:
    policy.recent(auth.session)
    credential = repo.mfa(auth.user.id)
    require(
        not credential or not credential.enabled or auth.session.mfa_verified,
        "Recent MFA reauthentication required",
        403,
    )
    return auth


RecentIdentityDep = Annotated[Identity, Depends(require_recent)]
