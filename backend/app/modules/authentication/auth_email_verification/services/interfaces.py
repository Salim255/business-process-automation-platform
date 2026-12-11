from typing import Protocol
from uuid import UUID


class IEmailVerificationService(Protocol):
    def request(self, user_id: UUID) -> None: ...
    def verify(self, token: str, subject: str) -> None: ...
