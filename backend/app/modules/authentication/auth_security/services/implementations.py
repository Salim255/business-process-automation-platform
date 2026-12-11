from app.core.errors import BusinessError, require
from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    ISecurityEventRecorder,
    ITokenHasher,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository
from app.modules.authentication.auth_shared.types.records import BrowserSession


class AuthenticationPolicyService:
    def __init__(
        self,
        repository: IAuthenticationRepository,
        clock: IClock,
        tokens: ITokenHasher,
        audit: ISecurityEventRecorder,
        recent_seconds: int,
    ):
        self.repo, self.clock, self.tokens, self.audit, self.recent_seconds = (
            repository,
            clock,
            tokens,
            audit,
            recent_seconds,
        )

    def limit(self, action: str, subject: str, maximum: int = 20, seconds: int = 60) -> None:
        count = self.repo.throttle(
            self.tokens.digest(action + ":" + subject), self.clock.now(), seconds
        )
        if count > maximum:
            self.audit.record("authentication.rate_limited", reason=action)
            self.repo.commit_security_failure()
            raise BusinessError("Too many attempts; try again later", 429)

    def recent(self, session: BrowserSession) -> None:
        require(
            (self.clock.now() - session.authenticated_at).total_seconds() <= self.recent_seconds,
            "Recent reauthentication required",
            403,
        )

    def requires_mfa(self, user_id):
        return self.repo.requires_mfa(user_id)
