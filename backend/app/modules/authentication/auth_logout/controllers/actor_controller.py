from uuid import UUID

from fastapi import Response

from app.modules.authentication.auth_logout.controllers.router import router
from app.modules.authentication.auth_logout.dependencies.actor_dependencies import LogoutDep
from app.modules.authentication.auth_security.dependencies.actor_dependencies import (
    RecentIdentityDep,
)
from app.modules.authentication.auth_session.dependencies.actor_dependencies import IdentityDep
from app.modules.authentication.auth_shared.http import clear_session


@router.post("/logout")
def logout(response: Response, auth: IdentityDep, service: LogoutDep):
    service.logout(auth.user.id, auth.session.id)
    clear_session(response)
    return {"message": "Logged out"}


@router.post("/logout/all")
def logout_all(response: Response, auth: RecentIdentityDep, service: LogoutDep):
    service.logout(auth.user.id, None)
    clear_session(response)
    return {"message": "All sessions revoked"}


@router.delete("/sessions/{session_id}")
def revoke_session(
    session_id: UUID, response: Response, auth: RecentIdentityDep, service: LogoutDep
):
    service.logout(auth.user.id, session_id)
    if session_id == auth.session.id:
        clear_session(response)
    return {"message": "Session revoked"}
