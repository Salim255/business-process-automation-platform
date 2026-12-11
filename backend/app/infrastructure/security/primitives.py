import hashlib
import secrets
from datetime import datetime, timezone
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet, InvalidToken, MultiFernet

from app.core.errors import BusinessError, require


class Argon2PasswordHasher:
    def __init__(self):
        self._hasher = PasswordHasher()

    def hash(self, password: str) -> str:
        return self._hasher.hash(password)

    def verify(self, encoded: str, password: str) -> bool:
        try:
            return self._hasher.verify(encoded, password)
        except (VerificationError, InvalidHashError):
            return False


class SecureTokens:
    def generate(self) -> str:
        return secrets.token_urlsafe(48)

    def digest(self, value: str) -> str:
        return hashlib.sha256(value.encode()).hexdigest()


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc)


class FernetEncryption:
    def __init__(self, key_file: Path | None):
        self.key_file = key_file

    def _cipher(self) -> MultiFernet:
        require(
            self.key_file and self.key_file.is_file(),
            "Local security encryption key is not configured",
            503,
        )
        try:
            return MultiFernet(
                [
                    Fernet(key.strip())
                    for key in self.key_file.read_bytes().splitlines()
                    if key.strip()
                ]
            )
        except (ValueError, OSError):
            raise BusinessError("Security key configuration is invalid", 503) from None

    def encrypt(self, plaintext: str) -> str:
        return self._cipher().encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        try:
            return self._cipher().decrypt(ciphertext.encode()).decode()
        except InvalidToken:
            raise BusinessError(
                "Security credential cannot be decrypted; check key rotation configuration", 503
            ) from None
