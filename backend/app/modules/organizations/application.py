"""Organization application use cases. Transaction ownership belongs to the unit of work."""

from sqlalchemy import delete, select

from app.core.errors import require
from app.infrastructure.database.models import (
    Department,
    DepartmentMembership,
    Member,
    MemberRole,
    Organization,
    ReportingRelationship,
    Role,
    RolePermission,
    Session,
    Team,
    TeamMembership,
    User,
    UserProfile,
)
from app.modules.authentication.service import password_hash
from app.modules.organizations import service


def organizations(auth=None, db=None):
    return [
        {"id": o.id, "name": o.name}
        for o in db.scalars(select(Organization).join(Member).where(Member.user_id == auth.user.id))
    ]


def rename(data, ctx=None, db=None):
    ctx.demand("organization.manage")
    org = db.get(Organization, ctx.member.organization_id)
    org.name = data.name
    service.audit(db, ctx, "organization.renamed", org.id)
    return {"id": org.id, "name": org.name}


def users(ctx=None, db=None, q="", page=1, size=50):
    ctx.demand("organization.manage")
    rows = db.execute(
        select(Member, User)
        .join(User)
        .where(Member.organization_id == ctx.member.organization_id, User.name.ilike(f"%{q}%"))
        .order_by(User.name)
        .offset((page - 1) * size)
        .limit(size)
    )
    return [
        {
            "id": u.id,
            "member_id": m.id,
            "name": u.name,
            "email": u.email,
            "active": u.active,
            "roles": list(
                db.scalars(select(MemberRole.role_name).where(MemberRole.member_id == m.id))
            ),
            "departments": list(
                db.scalars(
                    select(DepartmentMembership.department_id).where(
                        DepartmentMembership.member_id == m.id
                    )
                )
            ),
        }
        for (m, u) in rows
    ]


def create_user(data, ctx=None, db=None):
    ctx.demand("users.manage")
    require(
        not db.scalar(select(User).where(User.email == data.email.lower())),
        "Email already exists",
        409,
    )
    user = User(
        email=data.email.lower(), name=data.name, password_hash=password_hash(data.password)
    )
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


def activation(member_id, data, ctx=None, db=None):
    ctx.demand("users.manage")
    member = service.owned(db, Member, member_id, ctx.member.organization_id)
    user = db.get(User, member.user_id)
    require(
        len(list(db.scalars(select(Member).where(Member.user_id == user.id)))) == 1,
        "Multi-organization account activation requires operator administration",
        403,
    )
    require(user.id != ctx.user.id, "You cannot deactivate your own account")
    user.active = data.active
    db.execute(delete(Session).where(Session.user_id == user.id))
    service.audit(db, ctx, "user.activation_changed", user.id)
    from app.infrastructure.security.audit import SecurityEventRecorder

    SecurityEventRecorder(db).record(
        "account.activated" if user.active else "account.deactivated",
        user.id,
        ctx.member.organization_id,
    )
    return {"active": user.active}


def user_roles(member_id, data, ctx=None, db=None):
    ctx.demand("users.manage")
    member = service.owned(db, Member, member_id, ctx.member.organization_id)
    require(member.id != ctx.member.id, "Ask another administrator to change your roles")
    db.execute(delete(MemberRole).where(MemberRole.member_id == member.id))
    for role in set(data.roles):
        db.add(MemberRole(member_id=member.id, role_name=role))
    service.audit(db, ctx, "user.roles_changed", member.id)
    return {"roles": data.roles}


def roles(ctx=None, db=None):
    ctx.demand("users.manage")
    return [
        {
            "name": r.name,
            "label": r.label,
            "permissions": list(
                db.scalars(
                    select(RolePermission.permission_name).where(RolePermission.role_name == r.name)
                )
            ),
        }
        for r in db.scalars(select(Role))
    ]


def departments(ctx=None, db=None):
    rows = db.scalars(
        select(Department)
        .where(Department.organization_id == ctx.member.organization_id)
        .order_by(Department.name)
    )
    return [
        {
            "id": d.id,
            "name": d.name,
            "parent_id": d.parent_id,
            "manager_id": d.manager_id,
            "version": d.version,
            "members": list(
                db.scalars(
                    select(DepartmentMembership.member_id).where(
                        DepartmentMembership.department_id == d.id
                    )
                )
            ),
        }
        for d in rows
    ]


def create_department(data, ctx=None, db=None):
    obj = service.department(db, ctx, data)
    return {"id": obj.id, "name": obj.name, "version": obj.version}


def update_department(key, data, ctx=None, db=None):
    obj = service.department(db, ctx, data, key)
    return {"id": obj.id, "name": obj.name, "version": obj.version}


def department_member(key, data, ctx=None, db=None):
    ctx.demand("organization.manage")
    service.owned(db, Department, key, ctx.member.organization_id)
    service.eligible_member(db, data.member_id, ctx.member.organization_id)
    if not db.get(DepartmentMembership, (key, data.member_id)):
        db.add(DepartmentMembership(department_id=key, member_id=data.member_id))
        service.audit(db, ctx, "department.member_added", key)
    return {"message": "Member assigned"}


def teams(ctx=None, db=None):
    return [
        {
            "id": t.id,
            "name": t.name,
            "members": list(
                db.scalars(select(TeamMembership.member_id).where(TeamMembership.team_id == t.id))
            ),
        }
        for t in db.scalars(select(Team).where(Team.organization_id == ctx.member.organization_id))
    ]


def create_team(data, ctx=None, db=None):
    ctx.demand("organization.manage")
    obj = Team(organization_id=ctx.member.organization_id, name=data.name)
    db.add(obj)
    db.flush()
    service.audit(db, ctx, "team.created", obj.id)
    return {"id": obj.id, "name": obj.name}


def team_member(key, data, ctx=None, db=None):
    ctx.demand("organization.manage")
    service.owned(db, Team, key, ctx.member.organization_id)
    service.eligible_member(db, data.member_id, ctx.member.organization_id)
    if not db.get(TeamMembership, (key, data.member_id)):
        db.add(TeamMembership(team_id=key, member_id=data.member_id))
        service.audit(db, ctx, "team.member_added", key)
    return {"message": "Member assigned"}


def reporting(ctx=None, db=None):
    ctx.demand("organization.manage")
    return [
        {"employee_id": r.employee_id, "manager_id": r.manager_id}
        for r in db.scalars(
            select(ReportingRelationship)
            .join(Member, Member.id == ReportingRelationship.employee_id)
            .where(Member.organization_id == ctx.member.organization_id)
        )
    ]


def set_reporting(data, ctx=None, db=None):
    service.reporting(db, ctx, data.employee_id, data.manager_id)
    return {"message": "Reporting relationship saved"}


def create_organization(data, ctx=None, db=None):
    ctx.demand("organization.manage")
    organization = Organization(name=data.name)
    db.add(organization)
    db.flush()
    member = Member(organization_id=organization.id, user_id=ctx.user.id)
    db.add(member)
    db.flush()
    db.add(MemberRole(member_id=member.id, role_name="administrator"))
    from app.infrastructure.database.models import AuditEvent

    db.add(
        AuditEvent(
            organization_id=organization.id,
            actor_id=ctx.user.id,
            event_type="organization.created",
            entity_id=organization.id,
        )
    )
    return {"id": organization.id, "name": organization.name, "member_id": member.id}


def update_team(key, data, ctx, db):
    ctx.demand("organization.manage")
    team = service.owned(db, Team, key, ctx.member.organization_id)
    team.name = data.name
    service.audit(db, ctx, "team.renamed", key)
    return {"id": team.id, "name": team.name}


def remove_member(kind, key, member_id, ctx, db):
    ctx.demand("organization.manage")
    model, membership = (
        (Department, DepartmentMembership) if kind == "departments" else (Team, TeamMembership)
    )
    service.owned(db, model, key, ctx.member.organization_id)
    service.owned(db, Member, member_id, ctx.member.organization_id)
    row = db.get(membership, (key, member_id))
    require(row, "Membership not found", 404)
    db.delete(row)
    service.audit(db, ctx, kind + ".member_removed", key)
    return {"message": "Member removed"}
