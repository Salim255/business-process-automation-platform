from uuid import UUID, uuid4

from app.core.errors import require
from app.modules.authentication.auth_password.services.interfaces import IPasswordPolicyService
from app.modules.authentication.auth_security.services.interfaces import (
    IAuthenticationPolicyService,
)
from app.modules.authentication.auth_shared.contracts.primitives import (
    IPasswordHasher,
    ISecurityEventRecorder,
)
from app.modules.authentication.auth_shared.contracts.repository import IAuthenticationRepository
from app.modules.authentication.auth_shared.grants import OneTimeGrants
from app.modules.authentication.auth_shared.types.records import Account


class RegistrationService:
    def __init__(
        self,
        repository: IAuthenticationRepository,
        grants: OneTimeGrants,
        passwords: IPasswordPolicyService,
        hasher: IPasswordHasher,
        policy: IAuthenticationPolicyService,
        audit: ISecurityEventRecorder,
    ):
        self.repo, self.grants, self.passwords, self.hasher, self.policy, self.audit = (
            repository,
            grants,
            passwords,
            hasher,
            policy,
            audit,
        )

    def register(self, token: str, name: str, password: str, subject: str) -> None:
        self.policy.limit("signup", subject, 10, 900)
        self.passwords.validate(password)
        grant = self.grants.valid("invitation", token, lock=True)
        require(
            not self.repo.account(email=grant.email),
            "Existing account holders must sign in to accept this invitation",
            409,
        )
        account = Account(
            uuid4(), grant.email, name, self.hasher.hash(password), True, email_verified=True
        )
        self.repo.save_account(account)
        self.repo.add_membership(account.id, grant.organization_id, grant.roles)
        self.grants.consume("invitation", grant)
        self.audit.record("invitation.accepted", account.id, grant.organization_id)
        self.audit.record("account.activated", account.id, grant.organization_id)

    def accept(self, token: str, user_id: UUID) -> None:
        grant = self.grants.valid("invitation", token, lock=True)
        account = self.repo.account(user_id=user_id, lock=True)
        require(
            account and account.active and account.email == grant.email,
            "Invitation does not belong to this account",
            403,
        )
        self.repo.add_membership(user_id, grant.organization_id, grant.roles)
        self.grants.consume("invitation", grant)
        self.audit.record("invitation.accepted", user_id, grant.organization_id)
