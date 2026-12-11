from typing import Protocol
from uuid import UUID


class IInvitationService(Protocol):
    def create(
        self, organization_id: UUID, issuer_id: UUID, email: str, roles: list[str]
    ) -> dict: ...
    def revoke(self, organization_id: UUID, invitation_id: UUID) -> None: ...
    def resend(self, organization_id: UUID, invitation_id: UUID) -> dict: ...
