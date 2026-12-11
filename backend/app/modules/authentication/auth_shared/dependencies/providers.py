from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.infrastructure.database.session import get_db, settings
from app.infrastructure.security.audit import SecurityEventRecorder
from app.infrastructure.security.notifications import LocalOutboxSender
from app.infrastructure.security.primitives import (
    Argon2PasswordHasher,
    FernetEncryption,
    SecureTokens,
    SystemClock,
)
from app.infrastructure.security.repository import SqlAuthenticationRepository
from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    IEncryptionService,
    INotificationSender,
    IPasswordHasher,
    ISecurityEventRecorder,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository
from app.modules.authentication.auth_shared.grants import OneTimeGrants

DatabaseDep = Annotated[Session, Depends(get_db)]


@lru_cache
def get_hasher() -> IPasswordHasher:
    return Argon2PasswordHasher()


def get_tokens() -> SecureTokens:
    return SecureTokens()


def get_clock() -> IClock:
    return SystemClock()


def get_repository(db: DatabaseDep) -> IAuthenticationRepository:
    return SqlAuthenticationRepository(db)


def get_audit(db: DatabaseDep) -> ISecurityEventRecorder:
    return SecurityEventRecorder(db)


def get_encryption() -> IEncryptionService:
    return FernetEncryption(settings.auth_key_file)


def get_sender(
    db: DatabaseDep,
    encryption: Annotated[IEncryptionService, Depends(get_encryption)],
    clock: Annotated[IClock, Depends(get_clock)],
) -> INotificationSender:
    return LocalOutboxSender(db, encryption, clock)


def get_grants(
    repo: Annotated[IAuthenticationRepository, Depends(get_repository)],
    clock: Annotated[IClock, Depends(get_clock)],
    tokens: Annotated[SecureTokens, Depends(get_tokens)],
    sender: Annotated[INotificationSender, Depends(get_sender)],
) -> OneTimeGrants:
    return OneTimeGrants(repo, clock, tokens, tokens, sender)


RepositoryDep = Annotated[IAuthenticationRepository, Depends(get_repository)]
ClockDep = Annotated[IClock, Depends(get_clock)]
TokenDep = Annotated[SecureTokens, Depends(get_tokens)]
HasherDep = Annotated[IPasswordHasher, Depends(get_hasher)]
AuditDep = Annotated[ISecurityEventRecorder, Depends(get_audit)]
EncryptionDep = Annotated[IEncryptionService, Depends(get_encryption)]
GrantsDep = Annotated[OneTimeGrants, Depends(get_grants)]
