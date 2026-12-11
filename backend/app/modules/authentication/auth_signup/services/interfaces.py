from typing import Protocol
from uuid import UUID


class IRegistrationService(Protocol):
    def register(self, token: str, name: str, password: str, subject: str) -> None: ...
    def accept(self, token: str, user_id: UUID) -> None: ...
