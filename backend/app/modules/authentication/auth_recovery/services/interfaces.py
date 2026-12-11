from typing import Protocol
from uuid import UUID


class IRecoveryCodeService(Protocol):
    def generate(self, user_id: UUID) -> list[str]: ...
    def verify(self, user_id: UUID, code: str) -> bool: ...
