from uuid import UUID

from app.modules.authentication.auth_session.services.interfaces import ISessionService
from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    ISecurityEventRecorder,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository


class LogoutService:
    def __init__(
        self,
        repository: IAuthenticationRepository,
        sessions: ISessionService,
        clock: IClock,
        audit: ISecurityEventRecorder,
    ):
        self.repo, self.sessions, self.clock, self.audit = repository, sessions, clock, audit

    def logout(self, user_id: UUID, session_id: UUID | None) -> None:
        if session_id:
            self.sessions.revoke(user_id, session_id)
        else:
            self.repo.revoke_sessions(user_id, self.clock.now())
        self.audit.record("authentication.logout", user_id)
