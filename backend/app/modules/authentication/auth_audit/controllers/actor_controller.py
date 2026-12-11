from typing import Annotated

from fastapi import Query

from app.modules.authentication.auth_audit.controllers.router import router
from app.modules.authentication.auth_audit.dependencies.actor_dependencies import AdministrationDep
from app.modules.authentication.auth_session.dependencies.actor_dependencies import IdentityDep
from app.modules.authorization.authz_tenant.dependencies import ContextDep


@router.get("/audit")
def personal(auth: IdentityDep, service: AdministrationDep, page: Annotated[int, Query(ge=1)] = 1):
    return service.events(auth.user.id, page=page)


@router.get("/audit/organization")
def organization(
    ctx: ContextDep, service: AdministrationDep, page: Annotated[int, Query(ge=1)] = 1
):
    ctx.demand("audit.read")
    return service.events(ctx.user.id, ctx.member.organization_id, page)
