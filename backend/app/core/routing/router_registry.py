from fastapi import APIRouter, FastAPI

from app.api import business, definitions, organization, system
from app.core.routing.router_constants import API_PREFIX, AUTH_PREFIX
from app.modules.authentication.auth_audit.controllers import router as audit
from app.modules.authentication.auth_email_verification.controllers import router as verification
from app.modules.authentication.auth_invitation.controllers import router as invitation
from app.modules.authentication.auth_login.controllers import router as login
from app.modules.authentication.auth_logout.controllers import router as logout
from app.modules.authentication.auth_mfa.controllers import router as mfa
from app.modules.authentication.auth_password.controllers import router as password
from app.modules.authentication.auth_password_reset.controllers import router as reset
from app.modules.authentication.auth_recovery.controllers import router as recovery
from app.modules.authentication.auth_security.controllers import router as security
from app.modules.authentication.auth_session.controllers import router as session
from app.modules.authentication.auth_signup.controllers import router as signup


def register_routers(app: FastAPI) -> None:
    auth = APIRouter(prefix=AUTH_PREFIX)
    for child in (
        login,
        logout,
        session,
        password,
        reset,
        verification,
        signup,
        invitation,
        mfa,
        recovery,
        security,
        audit,
    ):
        auth.include_router(child)
    for router in (auth, organization.router, definitions.router, business.router, system.router):
        app.include_router(router, prefix=API_PREFIX)

    app.include_router(system.docs_router)
