from fastapi import Response

from app.api.schemas import PasswordChange
from app.modules.authentication.auth_password.controllers.router import router
from app.modules.authentication.auth_password.dependencies.actor_dependencies import (
    PasswordChangeDep,
)
from app.modules.authentication.auth_security.dependencies.actor_dependencies import (
    RecentIdentityDep,
)
from app.modules.authentication.auth_shared.http import clear_session


@router.post("/password")
def change(
    data: PasswordChange, response: Response, auth: RecentIdentityDep, service: PasswordChangeDep
):
    service.change(auth.user.id, auth.session, data.old_password, data.new_password)
    clear_session(response)
    return {"message": "Password changed; sign in again"}
