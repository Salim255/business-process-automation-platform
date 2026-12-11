from uuid import UUID

from app.core.errors import require
from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    ISecurityEventRecorder,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository
from app.modules.authentication.auth_shared.grants import OneTimeGrants

ROLES = frozenset({"administrator", "designer", "manager", "employee", "finance", "auditor"})


class InvitationService:
    def __init__(
        self,
        repository: IAuthenticationRepository,
        grants: OneTimeGrants,
        clock: IClock,
        audit: ISecurityEventRecorder,
    ):
        self.repo, self.grants, self.clock, self.audit = repository, grants, clock, audit

    def create(self, organization_id: UUID, issuer_id: UUID, email: str, roles: list[str]) -> dict:
        require(bool(roles) and set(roles) <= ROLES, "Invalid invitation roles")
        account = self.repo.account(email=email.lower())
        grant = self.grants.issue(
            "invitation",
            email.lower(),
            user_id=account.id if account else None,
            organization_id=organization_id,
            issuer_id=issuer_id,
            roles=sorted(set(roles)),
            seconds=86400,
        )
        self.audit.record("invitation.created", issuer_id, organization_id)
        return {
            "id": grant.id,
            "email": grant.email,
            "roles": grant.roles,
            "expires_at": grant.expires_at,
        }

    def revoke(self, organization_id: UUID, invitation_id: UUID) -> None:
        grant = self.repo.invitation_by_id(invitation_id, lock=True)
        require(grant and grant.organization_id == organization_id, "Invitation not found", 404)
        require(not grant.consumed_at, "Invitation already accepted", 409)
        grant.revoked_at = self.clock.now()
        self.repo.save_grant("invitation", grant)
        self.audit.record("invitation.revoked", grant.issuer_id, organization_id)

    def resend(self, organization_id: UUID, invitation_id: UUID) -> dict:
        grant = self.repo.invitation_by_id(invitation_id, lock=True)
        require(
            grant
            and grant.organization_id == organization_id
            and not grant.consumed_at
            and not grant.revoked_at,
            "Invitation not available",
            404,
        )
        self.revoke(organization_id, invitation_id)
        return self.create(organization_id, grant.issuer_id, grant.email, grant.roles)
