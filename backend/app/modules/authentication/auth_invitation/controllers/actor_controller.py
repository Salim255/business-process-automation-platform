from typing import Annotated
from uuid import UUID

from fastapi import Depends

from app.api.dependencies import Context, context
from app.modules.authentication.auth_invitation.controllers.router import router
from app.modules.authentication.auth_invitation.dependencies.actor_dependencies import InvitationDep
from app.modules.authentication.auth_invitation.schemas.requests import InvitationInput
from app.modules.authentication.auth_security.dependencies.actor_dependencies import (
    RecentIdentityDep,
)
from app.modules.authentication.auth_shared.dependencies.providers import RepositoryDep

ContextDep = Annotated[Context, Depends(context)]


@router.post("/invitations", status_code=201)
def create(data: InvitationInput, ctx: ContextDep, auth: RecentIdentityDep, service: InvitationDep):
    ctx.demand("users.manage")
    return service.create(ctx.member.organization_id, auth.user.id, data.email, data.roles)


@router.get("/invitations")
def invitations(ctx: ContextDep, repo: RepositoryDep):
    ctx.demand("users.manage")
    return repo.invitations(ctx.member.organization_id)


@router.delete("/invitations/{invitation_id}")
def revoke(invitation_id: UUID, ctx: ContextDep, auth: RecentIdentityDep, service: InvitationDep):
    ctx.demand("users.manage")
    service.revoke(ctx.member.organization_id, invitation_id)
    return {"message": "Invitation revoked"}


@router.post("/invitations/{invitation_id}/resend")
def resend(invitation_id: UUID, ctx: ContextDep, auth: RecentIdentityDep, service: InvitationDep):
    ctx.demand("users.manage")
    return service.resend(ctx.member.organization_id, invitation_id)
