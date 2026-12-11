from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse
from sqlalchemy import text

from app.infrastructure.database.session import engine

router = APIRouter()
docs_router = APIRouter()


@router.get("/health", tags=["health"])
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "database": "postgresql"}


@docs_router.get("/docs", include_in_schema=False)
def offline_docs():
    return FileResponse(Path(__file__).parent / "docs.html")
