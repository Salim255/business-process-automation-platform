from typing import Protocol
from uuid import UUID


class ILogoutService(Protocol):
    def logout(self, user_id: UUID, session_id: UUID | None) -> None: ...
