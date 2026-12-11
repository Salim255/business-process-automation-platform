from uuid import UUID

from app.core.errors import require
from app.modules.authentication.auth_security.services.interfaces import (
    IAuthenticationPolicyService,
)
from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    ISecurityEventRecorder,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository
from app.modules.authentication.auth_shared.grants import OneTimeGrants


class EmailVerificationService:
    def __init__(
        self,
        repository: IAuthenticationRepository,
        grants: OneTimeGrants,
        policy: IAuthenticationPolicyService,
        clock: IClock,
        audit: ISecurityEventRecorder,
    ):
        self.repo, self.grants, self.policy, self.clock, self.audit = (
            repository,
            grants,
            policy,
            clock,
            audit,
        )

    def request(self, user_id: UUID) -> None:
        self.policy.limit("verification-request", str(user_id), 3, 900)
        account = self.repo.account(user_id=user_id, lock=True)
        if not account.email_verified:
            self.repo.invalidate_grants("verification", user_id, self.clock.now())
            self.grants.issue(
                "verification", account.email, user_id=user_id, issuer_id=user_id, seconds=86400
            )

    def verify(self, token: str, subject: str) -> None:
        self.policy.limit("verification-consume", subject, 10, 900)
        grant = self.grants.valid("verification", token, lock=True)
        account = self.repo.account(user_id=grant.user_id, lock=True)
        require(
            account and account.active and account.email == grant.email, "Invalid or expired link"
        )
        account.email_verified = True
        self.repo.save_account(account)
        self.grants.consume("verification", grant)
        self.audit.record("email.verified", account.id)
