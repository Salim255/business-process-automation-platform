from dataclasses import dataclass
from typing import Callable
from uuid import UUID

from app.core.errors import require
from app.modules.authentication.auth_shared.types.records import Account


@dataclass(frozen=True)
class Membership:
    id: UUID
    organization_id: UUID
    user_id: UUID


@dataclass(frozen=True)
class Context:
    user: Account
    member: Membership
    permissions: frozenset[str]
    denied: Callable[[str], None]

    def can(self, permission: str) -> bool:
        return permission in self.permissions

    def demand(self, permission: str) -> None:
        if not self.can(permission):
            self.denied(permission)
            require(False, "Permission denied", 403)
