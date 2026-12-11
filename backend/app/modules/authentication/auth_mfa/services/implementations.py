from datetime import timedelta
from uuid import UUID

from app.core.errors import require
from app.modules.authentication.auth_mfa.services.interfaces import ITotpProvider
from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    IEncryptionService,
    ISecurityEventRecorder,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository
from app.modules.authentication.auth_shared.types.records import MfaSecret


class MfaService:
    def __init__(
        self,
        repository: IAuthenticationRepository,
        clock: IClock,
        encryption: IEncryptionService,
        totp: ITotpProvider,
        audit: ISecurityEventRecorder,
    ):
        self.repo, self.clock, self.encryption, self.totp, self.audit = (
            repository,
            clock,
            encryption,
            totp,
            audit,
        )

    def begin(self, user_id: UUID, email: str) -> dict:
        credential = self.repo.mfa(user_id, lock=True)
        require(not credential or not credential.enabled, "MFA is already enrolled", 409)
        secret = self.totp.secret()
        self.repo.save_mfa(
            MfaSecret(
                user_id,
                self.encryption.encrypt(secret),
                enrollment_expires_at=self.clock.now() + timedelta(minutes=10),
            )
        )
        return {"secret": secret, "provisioning_uri": self.totp.uri(secret, email)}

    def confirm(self, user_id: UUID, code: str) -> None:
        credential = self.repo.mfa(user_id, lock=True)
        require(
            credential
            and not credential.enabled
            and credential.enrollment_expires_at > self.clock.now(),
            "MFA enrollment expired or unavailable",
            409,
        )
        step = self.totp.matching_timecode(
            self.encryption.decrypt(credential.encrypted_secret), code
        )
        require(step is not None, "Invalid authentication code", 401)
        credential.enabled, credential.last_timecode, credential.enrollment_expires_at = (
            True,
            step,
            None,
        )
        self.repo.save_mfa(credential)
        self.audit.record("mfa.enrolled", user_id)

    def verify(self, user_id: UUID, code: str) -> bool:
        credential = self.repo.mfa(user_id, lock=True)
        if not credential or not credential.enabled:
            return False
        step = self.totp.matching_timecode(
            self.encryption.decrypt(credential.encrypted_secret), code
        )
        if step is None or step <= credential.last_timecode:
            return False
        credential.last_timecode = step
        self.repo.save_mfa(credential)
        return True

    def disable(self, user_id: UUID) -> None:
        require(
            not self.repo.requires_mfa(user_id), "Your organization requires MFA for your role", 403
        )
        credential = self.repo.mfa(user_id, lock=True)
        require(credential and credential.enabled, "MFA is not enabled", 409)
        credential.enabled = False
        credential.encrypted_secret = "revoked"
        self.repo.save_mfa(credential)
        self.repo.revoke_recovery(user_id, self.clock.now())
        self.repo.revoke_sessions(user_id, self.clock.now())
        self.audit.record("mfa.disabled", user_id)

    def status(self, user_id: UUID) -> dict:
        credential = self.repo.mfa(user_id)
        return {
            "enabled": bool(credential and credential.enabled),
            "required": self.repo.requires_mfa(user_id),
            "recovery_codes_remaining": self.repo.recovery_count(user_id),
        }
