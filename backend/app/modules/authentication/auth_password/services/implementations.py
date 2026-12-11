from pathlib import Path
from uuid import UUID

from app.core.errors import require
from app.modules.authentication.auth_password.services.interfaces import (
    IPasswordChangeService,
    IPasswordPolicyService,
)
from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    IPasswordHasher,
    ISecurityEventRecorder,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository
from app.modules.authentication.auth_shared.types.records import BrowserSession


class PasswordPolicy(IPasswordPolicyService):
    def __init__(self):
        self.blocked = frozenset(
            (Path(__file__).parents[1] / "constants/common-passwords.txt").read_text().splitlines()
        )

    def validate(self, password: str) -> None:
        require(15 <= len(password) <= 256, "Password must contain 15–256 characters")
        require(password.casefold() not in self.blocked, "Choose a less common password")


class PasswordChangeService(IPasswordChangeService):
    def __init__(
        self,
        repository: IAuthenticationRepository,
        hasher: IPasswordHasher,
        policy: IPasswordPolicyService,
        clock: IClock,
        audit: ISecurityEventRecorder,
        recent_seconds: int,
    ):
        self.repo, self.hasher, self.policy, self.clock, self.audit, self.recent_seconds = (
            repository,
            hasher,
            policy,
            clock,
            audit,
            recent_seconds,
        )

    def change(self, user_id: UUID, session: BrowserSession, old: str, new: str) -> None:
        require(
            (self.clock.now() - session.authenticated_at).total_seconds() <= self.recent_seconds,
            "Recent reauthentication required",
            403,
        )
        account = self.repo.account(user_id=user_id, lock=True)
        require(
            self.hasher.verify(account.password_hash, old), "Current password is incorrect", 403
        )
        self.policy.validate(new)
        account.password_hash = self.hasher.hash(new)
        self.repo.save_account(account)
        self.repo.revoke_sessions(user_id, self.clock.now())
        self.repo.invalidate_grants("reset", user_id, self.clock.now())
        self.audit.record("password.changed", user_id)
