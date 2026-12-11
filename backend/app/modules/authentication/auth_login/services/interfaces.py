from abc import ABC, abstractmethod
from typing import Protocol

from app.modules.authentication.auth_shared.types.records import Account, LoginResult


class ICredentialVerifier(Protocol):
    def verify(self, account: Account | None, password: str) -> bool: ...


class ILoginService(ABC):
    @abstractmethod
    def login(
        self, email: str, password: str, remember: bool, subject: str, device: str
    ) -> LoginResult: ...
