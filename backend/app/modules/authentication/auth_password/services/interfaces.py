from abc import ABC, abstractmethod
from uuid import UUID

from app.modules.authentication.auth_shared.types.records import BrowserSession


class IPasswordPolicyService(ABC):
    @abstractmethod
    def validate(self, password: str) -> None: ...


class IPasswordChangeService(ABC):
    @abstractmethod
    def change(self, user_id: UUID, session: BrowserSession, old: str, new: str) -> None: ...
