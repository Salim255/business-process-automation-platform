from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core import http_errors
from app.core.errors import BusinessError
from app.core.routing.router_registry import register_routers
from app.core.security_middleware import SecurityMiddleware
from app.infrastructure.database.session import settings


def create_app() -> FastAPI:
    application = FastAPI(
        title="Flowline · Business Process Automation",
        version="0.2.0",
        docs_url=None,
        redoc_url=None,
    )
    register_routers(application)
    for error, handler in [
        (BusinessError, http_errors.business_error),
        (IntegrityError, http_errors.conflict),
        (RequestValidationError, http_errors.validation_error),
        (HTTPException, http_errors.http_error),
    ]:
        application.add_exception_handler(error, handler)
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token", "X-Organization-ID"],
    )
    application.add_middleware(SecurityMiddleware, settings=settings)
    return application


app = create_app()
