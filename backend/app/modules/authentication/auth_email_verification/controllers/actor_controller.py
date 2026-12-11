from fastapi import Request

from app.modules.authentication.auth_email_verification.controllers.router import router
from app.modules.authentication.auth_email_verification.dependencies.actor_dependencies import (
    EmailVerificationDep,
)
from app.modules.authentication.auth_session.dependencies.actor_dependencies import IdentityDep
from app.modules.authentication.auth_shared.http import subject
from app.modules.authentication.auth_shared.schemas import TokenInput


@router.post("/email-verification/request")
def request_verification(auth: IdentityDep, service: EmailVerificationDep):
    service.request(auth.user.id)
    return {"message": "Verification instructions queued locally if required"}


@router.post("/email-verification/confirm")
def verify(data: TokenInput, request: Request, service: EmailVerificationDep):
    service.verify(data.token, subject(request))
    return {"message": "Email verified"}
