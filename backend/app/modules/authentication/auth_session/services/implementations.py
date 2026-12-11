from datetime import timedelta
from uuid import UUID, uuid4

from app.core.errors import require
from app.modules.authentication.auth_session.services.interfaces import ISessionService
from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    ISecureTokenGenerator,
    ISecurityEventRecorder,
    ITokenHasher,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository
from app.modules.authentication.auth_shared.types.records import (
    Account,
    BrowserSession,
    SessionIssue,
)


class SessionService(ISessionService):
    def __init__(
        self,
        repository: IAuthenticationRepository,
        clock: IClock,
        generator: ISecureTokenGenerator,
        hashes: ITokenHasher,
        audit: ISecurityEventRecorder,
        ttl: int,
        remember_ttl: int,
        idle: int,
    ):
        self.repo, self.clock, self.generator, self.hashes, self.audit = (
            repository,
            clock,
            generator,
            hashes,
            audit,
        )
        self.ttl, self.remember_ttl, self.idle = ttl, remember_ttl, idle

    def create(self, user_id: UUID, remember: bool, mfa: bool, device: str) -> SessionIssue:
        stamp = self.clock.now()
        token, csrf = self.generator.generate(), self.generator.generate()
        session = BrowserSession(
            uuid4(),
            user_id,
            self.hashes.digest(token),
            self.hashes.digest(csrf),
            stamp,
            stamp + timedelta(seconds=self.remember_ttl if remember else self.ttl),
            stamp,
            stamp,
            stamp,
            remember=remember,
            mfa_verified=mfa,
            device_label=device[:160],
        )
        self.repo.save_session(session)
        self.audit.record("session.created", user_id)
        return SessionIssue(session, token, csrf)

    def validate(self, token: str) -> tuple[Account, BrowserSession]:
        session = self.repo.session(token_hash=self.hashes.digest(token))
        stamp = self.clock.now()
        account = self.repo.account(user_id=session.user_id, lock=True) if session else None
        # Reload after acquiring the account lock so concurrent revocation cannot be overwritten.
        session = (
            self.repo.session(token_hash=self.hashes.digest(token), lock=True) if session else None
        )
        require(
            account
            and account.active
            and session
            and not session.revoked_at
            and session.expires_at > stamp
            and (stamp - session.last_seen_at).total_seconds() < self.idle,
            "Authentication required",
            401,
        )
        require(
            not self.repo.requires_mfa(account.id) or session.mfa_verified,
            "MFA authentication required",
            401,
        )
        session.last_seen_at = stamp
        self.repo.save_session(session)
        return account, session

    def rotate(self, session: BrowserSession) -> SessionIssue:
        token, csrf = self.generator.generate(), self.generator.generate()
        session.token_hash, session.csrf_hash = self.hashes.digest(token), self.hashes.digest(csrf)
        session.rotated_at = self.clock.now()
        self.repo.save_session(session)
        self.audit.record("session.rotated", session.user_id)
        return SessionIssue(session, token, csrf)

    def revoke(self, user_id: UUID, session_id: UUID) -> None:
        session = self.repo.session(session_id=session_id, lock=True)
        require(session and session.user_id == user_id, "Session not found", 404)
        session.revoked_at = self.clock.now()
        self.repo.save_session(session)
        self.audit.record("session.revoked", user_id)

    def list_active(self, user_id: UUID, current_id: UUID) -> list[dict]:
        stamp = self.clock.now()
        return [
            {
                "id": s.id,
                "created_at": s.created_at,
                "last_seen_at": s.last_seen_at,
                "expires_at": s.expires_at,
                "device_label": s.device_label,
                "current": s.id == current_id,
                "mfa_verified": s.mfa_verified,
            }
            for s in self.repo.sessions(user_id)
            if not s.revoked_at
            and s.expires_at > stamp
            and (stamp - s.last_seen_at).total_seconds() < self.idle
        ]
