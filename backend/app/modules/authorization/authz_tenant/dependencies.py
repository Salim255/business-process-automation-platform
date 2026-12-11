from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request

from app.core.errors import require
from app.infrastructure.security.authorization import SqlAuthorizationRepository
from app.modules.authentication.auth_session.dependencies.actor_dependencies import IdentityDep
from app.modules.authentication.auth_shared.dependencies.providers import AuditDep, DatabaseDep
from app.modules.authorization.authz_shared.types import Context


def context(request: Request, auth: IdentityDep, db: DatabaseDep, audit: AuditDep) -> Context:
    try:
        organization_id = UUID(request.headers.get("X-Organization-ID", ""))
    except ValueError:
        require(False, "Select an organization", 400)
    repository = SqlAuthorizationRepository(db)
    membership = repository.membership(auth.user.id, organization_id)
    if not membership:
        audit.denied(auth.user.id, None, "tenant.access")
        require(False, "Organization access denied", 403)
    return Context(
        auth.user,
        membership,
        repository.permissions(membership.id),
        lambda permission: audit.denied(auth.user.id, organization_id, permission),
    )


ContextDep = Annotated[Context, Depends(context)]
