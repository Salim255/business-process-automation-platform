from app.modules.authentication.auth_audit.dependencies.actor_dependencies import AdministrationDep
from app.modules.authentication.auth_security.controllers.router import router
from app.modules.authentication.auth_security.dependencies.actor_dependencies import (
    RecentIdentityDep,
)
from app.modules.authentication.auth_security.schemas.requests import PolicyInput
from app.modules.authorization.authz_tenant.dependencies import ContextDep


@router.get("/security/policy")
def policy(ctx: ContextDep, service: AdministrationDep):
    ctx.demand("organization.manage")
    return service.policy(ctx.member.organization_id)


@router.put("/security/policy")
def set_policy(
    data: PolicyInput, ctx: ContextDep, auth: RecentIdentityDep, service: AdministrationDep
):
    ctx.demand("organization.manage")
    return service.set_policy(ctx.member.organization_id, auth.user.id, data.require_privileged_mfa)


@router.get("/security/outbox")
def outbox(ctx: ContextDep, auth: RecentIdentityDep, service: AdministrationDep):
    ctx.demand("users.manage")
    return service.outbox(auth.user.id, ctx.member.organization_id)
