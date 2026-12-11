from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException

from app.api import auth, business, definitions, organization
from app.core.errors import BusinessError
from app.infrastructure.database.session import engine

app = FastAPI(
    title="Flowline · Business Process Automation", version="0.1.0", docs_url=None, redoc_url=None
)
for router in (auth.router, organization.router, definitions.router, business.router):
    app.include_router(router, prefix="/api/v1")


@app.exception_handler(BusinessError)
async def business_error(request: Request, exc: BusinessError):
    return JSONResponse({"error": {"message": exc.message}}, status_code=exc.status)


@app.exception_handler(IntegrityError)
async def conflict(request: Request, exc: IntegrityError):
    return JSONResponse(
        {"error": {"message": "Conflicting record or invalid relationship"}}, status_code=409
    )


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/v1/health", tags=["health"])
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "database": "postgresql"}


@app.get("/docs", include_in_schema=False)
def offline_docs():
    return FileResponse(Path(__file__).parent / "api" / "docs.html")


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    details = [
        {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"]}
        for error in exc.errors()
    ]
    return JSONResponse(
        {
            "error": {
                "message": "; ".join(item["field"] + ": " + item["message"] for item in details),
                "details": details,
            }
        },
        status_code=422,
    )


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return JSONResponse({"error": {"message": str(exc.detail)}}, status_code=exc.status_code)
