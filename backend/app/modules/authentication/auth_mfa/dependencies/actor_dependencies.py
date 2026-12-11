from typing import Annotated

from fastapi import Depends

from app.infrastructure.security.totp import PyOtpProvider
from app.modules.authentication.auth_mfa.services.implementations import MfaService
from app.modules.authentication.auth_mfa.services.interfaces import (
    IMfaService,
    ITotpProvider,
)
from app.modules.authentication.auth_shared.dependencies.providers import (
    AuditDep,
    ClockDep,
    EncryptionDep,
    RepositoryDep,
)


def get_totp(clock: ClockDep) -> ITotpProvider:
    return PyOtpProvider(clock)


TotpDep = Annotated[ITotpProvider, Depends(get_totp)]


def get_mfa_service(
    repo: RepositoryDep, clock: ClockDep, encryption: EncryptionDep, totp: TotpDep, audit: AuditDep
) -> IMfaService:
    return MfaService(repo, clock, encryption, totp, audit)


MfaDep = Annotated[IMfaService, Depends(get_mfa_service)]
