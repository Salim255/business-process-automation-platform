from fastapi import Response

from app.api.schemas import Profile
from app.infrastructure.database.session import settings
from app.modules.authentication.auth_session.controllers.router import router
from app.modules.authentication.auth_session.dependencies.actor_dependencies import (
    IdentityDep,
    SessionServiceDep,
)
from app.modules.authentication.auth_shared.dependencies.facade import FacadeDep
from app.modules.authentication.auth_shared.dependencies.providers import ClockDep, RepositoryDep
from app.modules.authentication.auth_shared.http import set_session
from app.modules.authentication.auth_shared.schemas import Reauthentication


@router.get("/me")
def current(auth: IdentityDep, repo: RepositoryDep, clock: ClockDep):
    return {
        **repo.profile(auth.user.id),
        "rotation_due": (clock.now() - auth.session.rotated_at).total_seconds()
        >= settings.session_rotation_seconds,
    }


@router.get("/sessions")
def sessions(auth: IdentityDep, service: SessionServiceDep):
    return service.list_active(auth.user.id, auth.session.id)


@router.post("/session/rotate")
def rotate(auth: IdentityDep, service: SessionServiceDep, response: Response):
    set_session(response, service.rotate(auth.session))
    return {"message": "Session renewed"}


@router.post("/reauthenticate")
def reauthenticate(
    data: Reauthentication, auth: IdentityDep, facade: FacadeDep, response: Response
):
    set_session(response, facade.reauthenticate(auth, data.password, data.code))
    return {"message": "Identity confirmed"}


@router.put("/profile")
def profile(data: Profile, auth: IdentityDep, repo: RepositoryDep):
    return repo.update_profile(auth.user.id, data.name, data.theme)
