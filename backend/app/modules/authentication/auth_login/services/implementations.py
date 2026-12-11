from datetime import timedelta
from uuid import uuid4

from app.core.errors import BusinessError
from app.modules.authentication.auth_login.services.interfaces import (
    ICredentialVerifier,
    ILoginService,
)
from app.modules.authentication.auth_security.services.interfaces import (
    IAuthenticationPolicyService,
)
from app.modules.authentication.auth_session.services.interfaces import ISessionService
from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    IPasswordHasher,
    ISecureTokenGenerator,
    ISecurityEventRecorder,
    ITokenHasher,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository
from app.modules.authentication.auth_shared.types.records import Challenge, LoginResult


class CredentialVerifier:
    def __init__(self, hasher: IPasswordHasher, dummy_hash: str):
        self.hasher, self.dummy_hash = hasher, dummy_hash

    def verify(self, account, password: str) -> bool:
        return self.hasher.verify(account.password_hash if account else self.dummy_hash, password)


class LoginService(ILoginService):
    def __init__(
        self,
        repository: IAuthenticationRepository,
        verifier: ICredentialVerifier,
        policy: IAuthenticationPolicyService,
        sessions: ISessionService,
        clock: IClock,
        generator: ISecureTokenGenerator,
        hashes: ITokenHasher,
        audit: ISecurityEventRecorder,
    ):
        self.repo, self.verifier, self.policy, self.sessions = (
            repository,
            verifier,
            policy,
            sessions,
        )
        self.clock, self.generator, self.hashes, self.audit = clock, generator, hashes, audit

    def login(
        self, email: str, password: str, remember: bool, subject: str, device: str
    ) -> LoginResult:
        self.policy.limit("login", subject)
        account = self.repo.account(email=email.strip().lower(), lock=True)
        valid = self.verifier.verify(account, password)
        stamp = self.clock.now()
        restricted = account and account.locked_until and account.locked_until > stamp
        if not account or not account.active or restricted or not valid:
            if account and not restricted:
                account.failed_logins = account.failed_logins + 1 if not account.locked_until else 1
                account.locked_until = (
                    stamp + timedelta(minutes=15) if account.failed_logins >= 5 else None
                )
                self.repo.save_account(account)
            self.repo.attempt(account.id if account else None, self.hashes.digest(subject), False)
            self.audit.record("authentication.failed", account.id if account else None)
            self.repo.commit_security_failure()
            raise BusinessError("Invalid credentials or temporarily locked account", 401)
        account.failed_logins, account.locked_until = 0, None
        self.repo.save_account(account)
        self.repo.attempt(account.id, self.hashes.digest(subject), True)
        credential = self.repo.mfa(account.id)
        if (credential and credential.enabled) or self.policy.requires_mfa(account.id):
            token, csrf = self.generator.generate(), self.generator.generate()
            challenge = Challenge(
                uuid4(),
                account.id,
                self.hashes.digest(token),
                self.hashes.digest(csrf),
                "mfa" if credential and credential.enabled else "enroll",
                stamp + timedelta(minutes=5),
                remember=remember,
            )
            self.repo.save_challenge(challenge)
            self.audit.record("authentication.challenge_started", account.id)
            return LoginResult(challenge=challenge, challenge_token=token, challenge_csrf=csrf)
        issue = self.sessions.create(account.id, remember, False, device)
        self.audit.record("authentication.succeeded", account.id, method="password")
        return LoginResult(user=self.repo.profile(account.id), session=issue)
