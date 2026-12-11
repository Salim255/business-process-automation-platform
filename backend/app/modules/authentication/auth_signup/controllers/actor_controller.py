from fastapi import Request

from app.modules.authentication.auth_session.dependencies.actor_dependencies import IdentityDep
from app.modules.authentication.auth_shared.http import subject
from app.modules.authentication.auth_shared.schemas import TokenInput
from app.modules.authentication.auth_signup.controllers.router import router
from app.modules.authentication.auth_signup.dependencies.actor_dependencies import SignupDep
from app.modules.authentication.auth_signup.schemas.requests import Registration


@router.post("/signup")
def register(data: Registration, request: Request, service: SignupDep):
    service.register(data.token, data.name, data.password, subject(request))
    return {"message": "Account activated; sign in to your workspace"}


@router.post("/invitations/accept")
def accept(data: TokenInput, auth: IdentityDep, service: SignupDep):
    service.accept(data.token, auth.user.id)
    return {"message": "Invitation accepted; refresh your workspace memberships"}
