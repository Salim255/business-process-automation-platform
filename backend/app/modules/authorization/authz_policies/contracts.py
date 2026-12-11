from typing import Protocol
from uuid import UUID

from app.modules.authorization.authz_shared.types import Membership


class IAuthorizationRepository(Protocol):
    def membership(self, user_id: UUID, organization_id: UUID) -> Membership | None: ...
    def permissions(self, member_id: UUID) -> frozenset[str]: ...
