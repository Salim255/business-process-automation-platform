from fastapi import Response

from app.modules.authentication.auth_mfa.controllers.router import router
from app.modules.authentication.auth_mfa.dependencies.actor_dependencies import MfaDep
from app.modules.authentication.auth_recovery.dependencies.actor_dependencies import RecoveryDep
from app.modules.authentication.auth_security.dependencies.actor_dependencies import (
    PolicyDep,
    RecentIdentityDep,
)
from app.modules.authentication.auth_session.dependencies.actor_dependencies import (
    IdentityDep,
    SessionServiceDep,
)
from app.modules.authentication.auth_shared.http import clear_session, set_session
from app.modules.authentication.auth_shared.schemas import CodeInput


@router.get("/mfa")
def status(auth: IdentityDep, service: MfaDep):
    return service.status(auth.user.id)


@router.post("/mfa/enrollment")
def begin(auth: RecentIdentityDep, service: MfaDep, policy: PolicyDep):
    policy.limit("mfa-enrollment", str(auth.user.id), 5, 600)
    return service.begin(auth.user.id, auth.user.email)


@router.post("/mfa/enrollment/confirm")
def confirm(
    data: CodeInput,
    response: Response,
    auth: RecentIdentityDep,
    service: MfaDep,
    sessions: SessionServiceDep,
    recovery: RecoveryDep,
    policy: PolicyDep,
):
    policy.limit("mfa-confirmation", str(auth.user.id), 5, 600)
    service.confirm(auth.user.id, data.code)
    auth.session.mfa_verified = True
    set_session(response, sessions.rotate(auth.session))
    return {
        "message": "MFA enabled. Save these recovery codes once.",
        "codes": recovery.generate(auth.user.id),
    }


@router.delete("/mfa")
def disable(response: Response, auth: RecentIdentityDep, service: MfaDep):
    service.disable(auth.user.id)
    clear_session(response)
    return {"message": "MFA disabled; sign in again"}
