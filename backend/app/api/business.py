from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session as DBSession

from app.api.dependencies import Context, context
from app.api.schemas import Decision, PurchaseInput, PurchaseUpdate
from app.infrastructure.database.session import get_db
from app.modules.requests import application

router = APIRouter(tags=["business"])


@router.get("/requests")
def requests(
    ctx: Context = Depends(context),
    db: DBSession = Depends(get_db),
    q: str = "",
    status: str = "",
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    return application.requests(ctx, db, q, status, page, size)


@router.post("/requests", status_code=201)
def create(data: PurchaseInput, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.create(data, ctx, db)


@router.get("/requests/{key}")
def detail(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.detail(key, ctx, db)


@router.post("/requests/{key}/submit")
def submit(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.submit(key, ctx, db)


@router.post("/requests/{key}/cancel")
def cancel(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.cancel(key, ctx, db)


@router.get("/tasks")
def tasks(
    ctx: Context = Depends(context),
    db: DBSession = Depends(get_db),
    status: str = "",
    q: str = "",
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    return application.tasks(ctx, db, status, q, page, size)


@router.get("/tasks/{key}")
def task_detail(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.task_detail(key, ctx, db)


@router.post("/tasks/{key}/decisions")
def decide(
    key: UUID, data: Decision, ctx: Context = Depends(context), db: DBSession = Depends(get_db)
):
    return application.decide(key, data, ctx, db)


@router.get("/executions")
def executions(
    ctx: Context = Depends(context),
    db: DBSession = Depends(get_db),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    return application.executions(ctx, db, page, size)


@router.get("/executions/{key}")
def execution(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.execution(key, ctx, db)


@router.get("/notifications")
def notifications(
    ctx: Context = Depends(context),
    db: DBSession = Depends(get_db),
    page: int = Query(1, ge=1),
    size: int = Query(30, ge=1, le=100),
):
    return application.notifications(ctx, db, page, size)


@router.post("/notifications/{key}/read")
def read(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.read(key, ctx, db)


@router.get("/audit")
def audit(
    ctx: Context = Depends(context),
    db: DBSession = Depends(get_db),
    page: int = Query(1, ge=1),
    size: int = Query(30, ge=1, le=100),
):
    return application.audit(ctx, db, page, size)


@router.get("/dashboard")
def dashboard(ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.dashboard(ctx, db)


@router.put("/requests/{key}")
def edit_request(
    key: UUID,
    data: PurchaseUpdate,
    ctx: Context = Depends(context),
    db: DBSession = Depends(get_db),
):
    return application.edit_request(key, data, ctx, db)
