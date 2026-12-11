from fastapi import Request, Response

from app.api.schemas import Login
from app.modules.authentication.auth_login.controllers.router import router
from app.modules.authentication.auth_login.dependencies.actor_dependencies import LoginServiceDep
from app.modules.authentication.auth_shared.dependencies.facade import FacadeDep
from app.modules.authentication.auth_shared.http import device, login_response, subject
from app.modules.authentication.auth_shared.schemas import CodeInput


@router.post("/login")
def login(data: Login, request: Request, response: Response, service: LoginServiceDep):
    return login_response(
        response,
        service.login(data.email, data.password, data.remember, subject(request), device(request)),
    )


@router.post("/login/challenge")
def challenge(data: CodeInput, request: Request, response: Response, facade: FacadeDep):
    return login_response(
        response,
        facade.complete(
            request.cookies.get("bpa_challenge", ""),
            request.headers.get("X-CSRF-Token", ""),
            data.code,
            subject(request),
            device(request),
        ),
    )


@router.post("/login/enrollment")
def begin_enrollment(request: Request, facade: FacadeDep):
    return facade.begin_required_enrollment(
        request.cookies.get("bpa_challenge", ""), request.headers.get("X-CSRF-Token", "")
    )


@router.post("/login/enrollment/confirm")
def confirm_enrollment(data: CodeInput, request: Request, response: Response, facade: FacadeDep):
    return login_response(
        response,
        facade.confirm_required_enrollment(
            request.cookies.get("bpa_challenge", ""),
            request.headers.get("X-CSRF-Token", ""),
            data.code,
            device(request),
        ),
    )
