from app.core.errors import require
from app.modules.authentication.auth_recovery.controllers.router import router
from app.modules.authentication.auth_recovery.dependencies.actor_dependencies import RecoveryDep
from app.modules.authentication.auth_security.dependencies.actor_dependencies import (
    RecentIdentityDep,
)
from app.modules.authentication.auth_shared.dependencies.providers import ClockDep, RepositoryDep


@router.post("/recovery-codes")
def regenerate(auth: RecentIdentityDep, service: RecoveryDep, repo: RepositoryDep):
    credential = repo.mfa(auth.user.id)
    require(credential and credential.enabled, "Enroll MFA before generating recovery codes", 409)
    return {"codes": service.generate(auth.user.id)}


@router.delete("/recovery-codes")
def revoke(auth: RecentIdentityDep, repo: RepositoryDep, clock: ClockDep):
    repo.revoke_recovery(auth.user.id, clock.now())
    return {"message": "Recovery codes revoked"}
