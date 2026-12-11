from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from app.core.errors import BusinessError
from app.infrastructure.database.session import engine
from app.api import auth, organization, definitions, business

app = FastAPI(title="Flowline · Business Process Automation", version="0.1.0")
for router in (auth.router, organization.router, definitions.router, business.router):
    app.include_router(router, prefix="/api/v1")

@app.exception_handler(BusinessError)
async def business_error(request: Request, exc: BusinessError):
    return JSONResponse({"error": {"message": exc.message}}, status_code=exc.status)

@app.exception_handler(IntegrityError)
async def conflict(request: Request, exc: IntegrityError):
    return JSONResponse({"error": {"message": "Conflicting record or invalid relationship"}}, status_code=409)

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
