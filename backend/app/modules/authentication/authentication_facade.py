"""Coordinates password, MFA/recovery and session actors; algorithms stay in child services."""

import hmac

from app.core.errors import BusinessError, require
from app.modules.authentication.auth_mfa.services.interfaces import IMfaService
from app.modules.authentication.auth_recovery.services.interfaces import IRecoveryCodeService
from app.modules.authentication.auth_security.services.interfaces import (
    IAuthenticationPolicyService,
)
from app.modules.authentication.auth_session.services.interfaces import ISessionService
from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    IPasswordHasher,
    ISecurityEventRecorder,
    ITokenHasher,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository
from app.modules.authentication.auth_shared.types.records import Identity, LoginResult


class AuthenticationFacade:
    def __init__(
        self,
        repository: IAuthenticationRepository,
        sessions: ISessionService,
        mfa: IMfaService,
        recovery: IRecoveryCodeService,
        policy: IAuthenticationPolicyService,
        hasher: IPasswordHasher,
        clock: IClock,
        hashes: ITokenHasher,
        audit: ISecurityEventRecorder,
    ):
        self.repo, self.sessions, self.mfa, self.recovery, self.policy = (
            repository,
            sessions,
            mfa,
            recovery,
            policy,
        )
        self.hasher, self.clock, self.hashes, self.audit = hasher, clock, hashes, audit

    def pending(self, token: str, csrf: str, purpose: str):
        challenge = self.repo.challenge(self.hashes.digest(token), lock=True)
        require(
            challenge
            and not challenge.consumed_at
            and challenge.expires_at > self.clock.now()
            and challenge.attempts < 5
            and challenge.purpose == purpose,
            "Authentication challenge expired or unavailable",
            401,
        )
        require(
            csrf and hmac.compare_digest(self.hashes.digest(csrf), challenge.csrf_hash),
            "CSRF validation failed",
            403,
        )
        account = self.repo.account(user_id=challenge.user_id, lock=True)
        require(account and account.active, "Authentication challenge unavailable", 401)
        return challenge, account

    def _finish(self, challenge, account, device):
        challenge.consumed_at = self.clock.now()
        self.repo.save_challenge(challenge)
        issue = self.sessions.create(account.id, challenge.remember, True, device)
        self.audit.record("authentication.succeeded", account.id, method="mfa")
        return LoginResult(user=self.repo.profile(account.id), session=issue)

    def complete(self, token: str, csrf: str, code: str, subject: str, device: str) -> LoginResult:
        self.policy.limit("challenge", subject, 20, 300)
        challenge, account = self.pending(token, csrf, "mfa")
        challenge.attempts += 1
        self.repo.save_challenge(challenge)
        if not (self.mfa.verify(account.id, code) or self.recovery.verify(account.id, code)):
            self.audit.record("authentication.challenge_failed", account.id)
            self.repo.commit_security_failure()
            raise BusinessError("Invalid authentication code", 401)
        return self._finish(challenge, account, device)

    def begin_required_enrollment(self, token: str, csrf: str) -> dict:
        _, account = self.pending(token, csrf, "enroll")
        self.policy.limit("challenge-enroll", str(account.id), 5, 300)
        return self.mfa.begin(account.id, account.email)

    def confirm_required_enrollment(
        self, token: str, csrf: str, code: str, device: str
    ) -> LoginResult:
        challenge, account = self.pending(token, csrf, "enroll")
        challenge.attempts += 1
        self.repo.save_challenge(challenge)
        self.mfa.confirm(account.id, code)
        return self._finish(challenge, account, device)

    def reauthenticate(self, auth: Identity, password: str, code: str):
        self.policy.limit("reauthentication", str(auth.user.id), 5, 300)
        account = self.repo.account(user_id=auth.user.id, lock=True)
        credential = self.repo.mfa(account.id)
        if not self.hasher.verify(account.password_hash, password) or (
            credential
            and credential.enabled
            and not (self.mfa.verify(account.id, code) or self.recovery.verify(account.id, code))
        ):
            self.audit.record("reauthentication.failed", account.id)
            self.repo.commit_security_failure()
            raise BusinessError("Reauthentication failed", 403)
        auth.session.authenticated_at = self.clock.now()
        auth.session.mfa_verified = bool(credential and credential.enabled)
        self.audit.record("reauthentication.succeeded", account.id)
        return self.sessions.rotate(auth.session)
