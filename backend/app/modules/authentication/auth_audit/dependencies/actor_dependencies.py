from typing import Annotated

from fastapi import Depends

from app.infrastructure.database.session import settings
from app.infrastructure.security.administration import SecurityAdministration
from app.modules.authentication.auth_security.services.interfaces import ISecurityAdministration
from app.modules.authentication.auth_shared.dependencies.providers import (
    AuditDep,
    ClockDep,
    DatabaseDep,
    EncryptionDep,
)


def get_administration(
    db: DatabaseDep, encryption: EncryptionDep, clock: ClockDep, audit: AuditDep
) -> ISecurityAdministration:
    return SecurityAdministration(
        db,
        encryption,
        clock,
        settings.app_env == "development" and settings.development_email_preview,
        audit,
    )


AdministrationDep = Annotated[ISecurityAdministration, Depends(get_administration)]
