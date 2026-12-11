from app.core.errors import require
from app.modules.authentication.auth_password.services.interfaces import IPasswordPolicyService
from app.modules.authentication.auth_security.services.interfaces import (
    IAuthenticationPolicyService,
)
from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    IPasswordHasher,
    ISecurityEventRecorder,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository
from app.modules.authentication.auth_shared.grants import OneTimeGrants


class PasswordResetService:
    def __init__(
        self,
        repository: IAuthenticationRepository,
        grants: OneTimeGrants,
        policy: IAuthenticationPolicyService,
        passwords: IPasswordPolicyService,
        hasher: IPasswordHasher,
        clock: IClock,
        audit: ISecurityEventRecorder,
    ):
        self.repo, self.grants, self.policy, self.passwords, self.hasher, self.clock, self.audit = (
            repository,
            grants,
            policy,
            passwords,
            hasher,
            clock,
            audit,
        )

    def request(self, email: str, subject: str) -> None:
        self.policy.limit("reset-ip", subject, 10, 900)
        self.policy.limit("reset-account", email.lower(), 3, 900)
        account = self.repo.account(email=email.lower(), lock=True)
        if account and account.active:
            self.repo.invalidate_grants("reset", account.id, self.clock.now())
            self.grants.issue("reset", account.email, user_id=account.id)
            self.audit.record("password.recovery_requested", account.id)

    def reset(self, token: str, password: str, subject: str) -> None:
        self.policy.limit("reset-consume", subject, 10, 900)
        self.passwords.validate(password)
        grant = self.grants.valid("reset", token, lock=True)
        account = self.repo.account(user_id=grant.user_id, lock=True)
        require(
            account and account.active and account.email == grant.email, "Invalid or expired link"
        )
        account.password_hash = self.hasher.hash(password)
        account.failed_logins, account.locked_until = 0, None
        self.repo.save_account(account)
        self.grants.consume("reset", grant)
        self.repo.invalidate_grants("reset", account.id, self.clock.now())
        self.repo.revoke_sessions(account.id, self.clock.now())
        self.audit.record("password.recovered", account.id)
