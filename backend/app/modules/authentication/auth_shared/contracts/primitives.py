from datetime import datetime
from typing import Protocol
from uuid import UUID


class IPasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...
    def verify(self, encoded: str, password: str) -> bool: ...


class ISecureTokenGenerator(Protocol):
    def generate(self) -> str: ...


class ITokenHasher(Protocol):
    def digest(self, value: str) -> str: ...


class IClock(Protocol):
    def now(self) -> datetime: ...


class IEncryptionService(Protocol):
    def encrypt(self, plaintext: str) -> str: ...
    def decrypt(self, ciphertext: str) -> str: ...


class INotificationSender(Protocol):
    def send(
        self,
        kind: str,
        email: str,
        token: str,
        user_id: UUID | None,
        organization_id: UUID | None = None,
        issuer_id: UUID | None = None,
    ) -> None: ...


class ISecurityEventRecorder(Protocol):
    def record(
        self,
        event_type: str,
        user_id: UUID | None = None,
        organization_id: UUID | None = None,
        **details: str,
    ) -> None: ...
