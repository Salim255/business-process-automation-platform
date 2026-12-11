from datetime import timedelta
from uuid import uuid4

from app.core.errors import require
from app.modules.authentication.auth_shared.contracts.primitives import (
    IClock,
    INotificationSender,
    ISecureTokenGenerator,
    ITokenHasher,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository
from app.modules.authentication.auth_shared.types.records import Grant


class OneTimeGrants:
    def __init__(
        self,
        repository: IAuthenticationRepository,
        clock: IClock,
        generator: ISecureTokenGenerator,
        hashes: ITokenHasher,
        sender: INotificationSender,
    ):
        self.repo, self.clock, self.generator, self.hashes, self.sender = (
            repository,
            clock,
            generator,
            hashes,
            sender,
        )

    def issue(
        self,
        kind,
        email,
        user_id=None,
        organization_id=None,
        issuer_id=None,
        roles=None,
        seconds=1800,
    ):
        token = self.generator.generate()
        grant = Grant(
            uuid4(),
            email,
            self.hashes.digest(token),
            self.clock.now() + timedelta(seconds=seconds),
            user_id=user_id,
            organization_id=organization_id,
            issuer_id=issuer_id,
            roles=roles or [],
        )
        self.repo.save_grant(kind, grant)
        self.sender.send(kind, email, token, user_id, organization_id, issuer_id)
        return grant

    def valid(self, kind, token, lock=False):
        grant = self.repo.grant(kind, self.hashes.digest(token), lock)
        require(
            grant
            and not grant.consumed_at
            and not grant.revoked_at
            and grant.expires_at > self.clock.now(),
            "Invalid or expired link",
            422,
        )
        return grant

    def consume(self, kind, grant):
        grant.consumed_at = self.clock.now()
        self.repo.save_grant(kind, grant)
