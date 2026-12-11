from uuid import UUID

from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    ISecureTokenGenerator,
    ISecurityEventRecorder,
    ITokenHasher,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository


class RecoveryCodeService:
    def __init__(
        self,
        repository: IAuthenticationRepository,
        clock: IClock,
        generator: ISecureTokenGenerator,
        hashes: ITokenHasher,
        audit: ISecurityEventRecorder,
    ):
        self.repo, self.clock, self.generator, self.hashes, self.audit = (
            repository,
            clock,
            generator,
            hashes,
            audit,
        )

    def generate(self, user_id: UUID) -> list[str]:
        self.repo.revoke_recovery(user_id, self.clock.now())
        codes = [self.generator.generate()[:24] for _ in range(10)]
        self.repo.add_recovery(user_id, [self.hashes.digest(code) for code in codes])
        self.audit.record("recovery.regenerated", user_id)
        return codes

    def verify(self, user_id: UUID, code: str) -> bool:
        consumed = self.repo.consume_recovery(user_id, self.hashes.digest(code), self.clock.now())
        if consumed:
            self.audit.record("recovery.used", user_id)
        return consumed
