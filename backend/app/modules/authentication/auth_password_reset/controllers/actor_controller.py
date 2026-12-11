from fastapi import Request

from app.modules.authentication.auth_password_reset.controllers.router import router
from app.modules.authentication.auth_password_reset.dependencies.actor_dependencies import (
    PasswordResetDep,
)
from app.modules.authentication.auth_password_reset.schemas.requests import NewPassword
from app.modules.authentication.auth_shared.http import subject
from app.modules.authentication.auth_shared.schemas import EmailInput


@router.post("/password-reset/request")
def request_reset(data: EmailInput, request: Request, service: PasswordResetDep):
    service.request(data.email, subject(request))
    return {
        "message": "If the account is eligible, recovery instructions will be delivered locally"
    }


@router.post("/password-reset/confirm")
def confirm_reset(data: NewPassword, request: Request, service: PasswordResetDep):
    service.reset(data.token, data.password, subject(request))
    return {"message": "Password reset; sign in again"}
