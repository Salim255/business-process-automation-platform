from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException

from app.core.errors import BusinessError


async def business_error(request: Request, exc: BusinessError):
    return JSONResponse({"error": {"message": exc.message}}, status_code=exc.status)


async def conflict(request: Request, exc: IntegrityError):
    return JSONResponse(
        {"error": {"message": "Conflicting record or invalid relationship"}}, status_code=409
    )


async def validation_error(request: Request, exc: RequestValidationError):
    details = [
        {"field": ".".join((str(part) for part in error["loc"])), "message": error["msg"]}
        for error in exc.errors()
    ]
    return JSONResponse(
        {
            "error": {
                "message": "; ".join((item["field"] + ": " + item["message"] for item in details)),
                "details": details,
            }
        },
        status_code=422,
    )


async def http_error(request: Request, exc: HTTPException):
    return JSONResponse({"error": {"message": str(exc.detail)}}, status_code=exc.status_code)
