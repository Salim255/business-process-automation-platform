from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, delete
from sqlalchemy.orm import Session as DBSession
from app.api.dependencies import context, identity, Context, Identity
from app.api.schemas import Name, UserCreate, UserUpdate, RolesUpdate, DepartmentInput, Membership, Reporting
from app.infrastructure.database.session import get_db
from app.infrastructure.database.models import (Organization, User, UserProfile, Member, MemberRole,
    Role, Permission, RolePermission, Department, DepartmentMembership, Team, TeamMembership,
    ReportingRelationship, Session)
from app.modules.organizations import service
from app.modules.authentication.service import password_hash
from app.core.errors import require

router = APIRouter(tags=["organization"])

@router.get("/organizations")
def organizations(auth: Identity = Depends(identity), db: DBSession = Depends(get_db)):
    return [{"id": o.id, "name": o.name} for o in db.scalars(select(Organization).join(Member).where(Member.user_id == auth.user.id))]

@router.put("/organizations/current")
def rename(data: Name, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    ctx.demand("organization.manage")
    org = db.get(Organization, ctx.member.organization_id)
    org.name = data.name
    service.audit(db, ctx, "organization.renamed", org.id)
    return {"id": org.id, "name": org.name}

@router.get("/users")
def users(ctx: Context = Depends(context), db: DBSession = Depends(get_db), q: str = "", page: int = Query(1, ge=1), size: int = Query(50, ge=1, le=100)):
    ctx.demand("organization.manage")
    rows = db.execute(select(Member, User).join(User).where(Member.organization_id == ctx.member.organization_id,
        User.name.ilike(f"%{q}%")).order_by(User.name).offset((page-1)*size).limit(size))
    return [{"id": u.id, "member_id": m.id, "name": u.name, "email": u.email, "active": u.active,
        "roles": list(db.scalars(select(MemberRole.role_name).where(MemberRole.member_id == m.id))),
        "departments": list(db.scalars(select(DepartmentMembership.department_id).where(DepartmentMembership.member_id == m.id)))} for m, u in rows]

@router.post("/users", status_code=201)
def create_user(data: UserCreate, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    ctx.demand("users.manage")
    require(not db.scalar(select(User).where(User.email == data.email.lower())), "Email already exists", 409)
    user = User(email=data.email.lower(), name=data.name, password_hash=password_hash(data.password))
    db.add(user)
    db.flush()
    db.add(UserProfile(user_id=user.id))
    member = Member(organization_id=ctx.member.organization_id, user_id=user.id)
    db.add(member)
    db.flush()
    for role in set(data.roles):
        db.add(MemberRole(member_id=member.id, role_name=role))
    service.audit(db, ctx, "user.created", user.id)
    return {"id": user.id, "member_id": member.id, "name": user.name}

@router.put("/users/{member_id}/activation")
def activation(member_id: UUID, data: UserUpdate, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    ctx.demand("users.manage")
    member = service.owned(db, Member, member_id, ctx.member.organization_id)
    user = db.get(User, member.user_id)
    # Global account changes cannot be made by an admin of just one of several tenants.
    require(len(list(db.scalars(select(Member).where(Member.user_id == user.id)))) == 1,
            "Multi-organization account activation requires operator administration", 403)
    require(user.id != ctx.user.id, "You cannot deactivate your own account")
    user.active = data.active
    db.execute(delete(Session).where(Session.user_id == user.id))
    service.audit(db, ctx, "user.activation_changed", user.id)
    return {"active": user.active}

@router.put("/users/{member_id}/roles")
def user_roles(member_id: UUID, data: RolesUpdate, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    ctx.demand("users.manage")
    member = service.owned(db, Member, member_id, ctx.member.organization_id)
    require(member.id != ctx.member.id, "Ask another administrator to change your roles")
    db.execute(delete(MemberRole).where(MemberRole.member_id == member.id))
    for role in set(data.roles):
        db.add(MemberRole(member_id=member.id, role_name=role))
    service.audit(db, ctx, "user.roles_changed", member.id)
    return {"roles": data.roles}

@router.get("/roles")
def roles(ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    ctx.demand("users.manage")
    return [{"name": r.name, "label": r.label, "permissions": list(db.scalars(select(RolePermission.permission_name).where(RolePermission.role_name == r.name)))} for r in db.scalars(select(Role))]

@router.get("/departments")
def departments(ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    rows = db.scalars(select(Department).where(Department.organization_id == ctx.member.organization_id).order_by(Department.name))
    return [{"id": d.id, "name": d.name, "parent_id": d.parent_id, "manager_id": d.manager_id,
        "version": d.version, "members": list(db.scalars(select(DepartmentMembership.member_id).where(DepartmentMembership.department_id == d.id)))} for d in rows]

@router.post("/departments", status_code=201)
def create_department(data: DepartmentInput, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    obj = service.department(db, ctx, data)
    return {"id": obj.id, "name": obj.name, "version": obj.version}

@router.put("/departments/{key}")
def update_department(key: UUID, data: DepartmentInput, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    obj = service.department(db, ctx, data, key)
    return {"id": obj.id, "name": obj.name, "version": obj.version}

@router.post("/departments/{key}/members")
def department_member(key: UUID, data: Membership, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    ctx.demand("organization.manage")
    service.owned(db, Department, key, ctx.member.organization_id)
    service.eligible_member(db, data.member_id, ctx.member.organization_id)
    if not db.get(DepartmentMembership, (key, data.member_id)):
        db.add(DepartmentMembership(department_id=key, member_id=data.member_id))
        service.audit(db, ctx, "department.member_added", key)
    return {"message": "Member assigned"}

@router.get("/teams")
def teams(ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return [{"id": t.id, "name": t.name, "members": list(db.scalars(select(TeamMembership.member_id).where(TeamMembership.team_id == t.id)))} for t in db.scalars(select(Team).where(Team.organization_id == ctx.member.organization_id))]

@router.post("/teams", status_code=201)
def create_team(data: Name, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    ctx.demand("organization.manage")
    obj = Team(organization_id=ctx.member.organization_id, name=data.name)
    db.add(obj)
    db.flush()
    service.audit(db, ctx, "team.created", obj.id)
    return {"id": obj.id, "name": obj.name}

@router.post("/teams/{key}/members")
def team_member(key: UUID, data: Membership, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    ctx.demand("organization.manage")
    service.owned(db, Team, key, ctx.member.organization_id)
    service.eligible_member(db, data.member_id, ctx.member.organization_id)
    if not db.get(TeamMembership, (key, data.member_id)):
        db.add(TeamMembership(team_id=key, member_id=data.member_id))
        service.audit(db, ctx, "team.member_added", key)
    return {"message": "Member assigned"}

@router.get("/reporting-relationships")
def reporting(ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    ctx.demand("organization.manage")
    return [{"employee_id": r.employee_id, "manager_id": r.manager_id} for r in db.scalars(select(ReportingRelationship).join(Member, Member.id == ReportingRelationship.employee_id).where(Member.organization_id == ctx.member.organization_id))]

@router.put("/reporting-relationships")
def set_reporting(data: Reporting, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    service.reporting(db, ctx, data.employee_id, data.manager_id)
    return {"message": "Reporting relationship saved"}
