"""Compatibility for existing provisioning code. HTTP actors use injected interfaces."""

from app.infrastructure.security.primitives import Argon2PasswordHasher, SecureTokens
from app.modules.authentication.auth_password.services.implementations import PasswordPolicy

_hasher = Argon2PasswordHasher()


def password_hash(password: str) -> str:
    PasswordPolicy().validate(password)
    return _hasher.hash(password)


def verify(encoded: str, password: str) -> bool:
    return _hasher.verify(encoded, password)


def digest(value: str) -> str:
    return SecureTokens().digest(value)
