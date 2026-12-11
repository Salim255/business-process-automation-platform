from abc import ABC, abstractmethod
from uuid import UUID

from app.modules.authentication.auth_shared.types.records import (
    Account,
    BrowserSession,
    SessionIssue,
)


class ISessionService(ABC):
    @abstractmethod
    def create(self, user_id: UUID, remember: bool, mfa: bool, device: str) -> SessionIssue: ...
    @abstractmethod
    def validate(self, token: str) -> tuple[Account, BrowserSession]: ...
    @abstractmethod
    def rotate(self, session: BrowserSession) -> SessionIssue: ...
    @abstractmethod
    def revoke(self, user_id: UUID, session_id: UUID) -> None: ...
    @abstractmethod
    def list_active(self, user_id: UUID, current_id: UUID) -> list[dict]: ...
