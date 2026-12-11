from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session as DBSession

from app.api.dependencies import Context, Identity, context, identity
from app.api.schemas import (
    DepartmentInput,
    Membership,
    Name,
    Reporting,
    RolesUpdate,
    UserCreate,
    UserUpdate,
)
from app.infrastructure.database.session import get_db
from app.modules.organizations import application

router = APIRouter(tags=["organization"])


@router.get("/organizations")
def organizations(auth: Identity = Depends(identity), db: DBSession = Depends(get_db)):
    return application.organizations(auth, db)


@router.put("/organizations/current")
def rename(data: Name, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.rename(data, ctx, db)


@router.get("/users")
def users(
    ctx: Context = Depends(context),
    db: DBSession = Depends(get_db),
    q: str = "",
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
):
    return application.users(ctx, db, q, page, size)


@router.post("/users", status_code=201)
def create_user(data: UserCreate, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.create_user(data, ctx, db)


@router.put("/users/{member_id}/activation")
def activation(
    member_id: UUID,
    data: UserUpdate,
    ctx: Context = Depends(context),
    db: DBSession = Depends(get_db),
):
    return application.activation(member_id, data, ctx, db)


@router.put("/users/{member_id}/roles")
def user_roles(
    member_id: UUID,
    data: RolesUpdate,
    ctx: Context = Depends(context),
    db: DBSession = Depends(get_db),
):
    return application.user_roles(member_id, data, ctx, db)


@router.get("/roles")
def roles(ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.roles(ctx, db)


@router.get("/departments")
def departments(ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.departments(ctx, db)


@router.post("/departments", status_code=201)
def create_department(
    data: DepartmentInput, ctx: Context = Depends(context), db: DBSession = Depends(get_db)
):
    return application.create_department(data, ctx, db)


@router.put("/departments/{key}")
def update_department(
    key: UUID,
    data: DepartmentInput,
    ctx: Context = Depends(context),
    db: DBSession = Depends(get_db),
):
    return application.update_department(key, data, ctx, db)


@router.post("/departments/{key}/members")
def department_member(
    key: UUID, data: Membership, ctx: Context = Depends(context), db: DBSession = Depends(get_db)
):
    return application.department_member(key, data, ctx, db)


@router.get("/teams")
def teams(ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.teams(ctx, db)


@router.post("/teams", status_code=201)
def create_team(data: Name, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.create_team(data, ctx, db)


@router.post("/teams/{key}/members")
def team_member(
    key: UUID, data: Membership, ctx: Context = Depends(context), db: DBSession = Depends(get_db)
):
    return application.team_member(key, data, ctx, db)


@router.get("/reporting-relationships")
def reporting(ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return application.reporting(ctx, db)


@router.put("/reporting-relationships")
def set_reporting(
    data: Reporting, ctx: Context = Depends(context), db: DBSession = Depends(get_db)
):
    return application.set_reporting(data, ctx, db)


@router.post("/organizations", status_code=201)
def create_organization(
    data: Name, ctx: Context = Depends(context), db: DBSession = Depends(get_db)
):
    return application.create_organization(data, ctx, db)


@router.put("/teams/{key}")
def update_team(
    key: UUID, data: Name, ctx: Context = Depends(context), db: DBSession = Depends(get_db)
):
    return application.update_team(key, data, ctx, db)


@router.delete("/departments/{key}/members/{member_id}")
def remove_department_member(
    key: UUID, member_id: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)
):
    return application.remove_member("departments", key, member_id, ctx, db)


@router.delete("/teams/{key}/members/{member_id}")
def remove_team_member(
    key: UUID, member_id: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)
):
    return application.remove_member("teams", key, member_id, ctx, db)
