import uuid

from sqlalchemy import select

from app.core.errors import require
from app.infrastructure.database.models import (
    AuditEvent,
    Department,
    Member,
    MemberRole,
    ReportingRelationship,
    User,
)

ROLE_PERMISSIONS = {
    "administrator": (
        "Organization administrator",
        {"organization.manage", "users.manage", "design.manage", "organization.read", "audit.read"},
    ),
    "designer": ("Process designer", {"design.manage"}),
    "manager": ("Department manager", {"department.read"}),
    "employee": ("Employee", set()),
    "finance": ("Finance reviewer", set()),
    "auditor": ("Process auditor", {"organization.read", "audit.read"}),
}


# Preserve legacy capabilities while publishing explicit action permissions for new policies.
from app.modules.authorization.authz_permissions.policies import (
    ADMIN_PERMISSIONS,
    BASE_PERMISSIONS,
    DESIGN_PERMISSIONS,
)

for _role, (_label, _permissions) in ROLE_PERMISSIONS.items():
    _permissions.update(BASE_PERMISSIONS)
    if _role in {"administrator", "designer"}:
        _permissions.update(DESIGN_PERMISSIONS)
    if _role == "administrator":
        _permissions.update(ADMIN_PERMISSIONS)


def owned(db, model, key, org):
    obj = db.get(model, key)
    require(obj and obj.organization_id == org, "Record not found", 404)
    return obj


def eligible_member(db, key, org):
    member = owned(db, Member, key, org)
    require(db.get(User, member.user_id).active, "Member is inactive")
    return member


def manager_eligible(db, key, org):
    member = eligible_member(db, key, org)
    roles = set(db.scalars(select(MemberRole.role_name).where(MemberRole.member_id == key)))
    require(bool(roles & {"manager", "administrator"}), "Manager role is required")
    return member


def audit(db, ctx, event, entity):
    db.add(
        AuditEvent(
            organization_id=ctx.member.organization_id,
            actor_id=ctx.user.id,
            event_type=event,
            entity_id=entity,
            correlation_id=uuid.uuid4(),
        )
    )


def department(db, ctx, data, key=None):
    ctx.demand("organization.manage")
    org = ctx.member.organization_id
    # Lock organization row to serialize hierarchy edits across the tenant.
    from app.infrastructure.database.models import Organization

    db.execute(select(Organization).where(Organization.id == org).with_for_update())
    obj = owned(db, Department, key, org) if key else Department(organization_id=org)
    if key:
        require(obj.version == data.version, "Department changed; refresh and retry", 409)
        obj.version += 1
    seen = {key} if key else set()
    parent = data.parent_id
    while parent:
        require(parent not in seen, "Circular department hierarchy")
        seen.add(parent)
        parent = owned(db, Department, parent, org).parent_id
    if data.manager_id:
        manager_eligible(db, data.manager_id, org)
    obj.name, obj.parent_id, obj.manager_id = data.name, data.parent_id, data.manager_id
    db.add(obj)
    db.flush()
    audit(db, ctx, "department.updated" if key else "department.created", obj.id)
    return obj


def reporting(db, ctx, employee, manager):
    ctx.demand("organization.manage")
    from app.infrastructure.database.models import Organization

    db.execute(
        select(Organization).where(Organization.id == ctx.member.organization_id).with_for_update()
    )
    eligible_member(db, employee, ctx.member.organization_id)
    manager_eligible(db, manager, ctx.member.organization_id)
    seen = {employee}
    cursor = manager
    while cursor:
        require(cursor not in seen, "Circular reporting relationship")
        seen.add(cursor)
        relationship = db.get(ReportingRelationship, cursor)
        cursor = relationship.manager_id if relationship else None
    obj = db.get(ReportingRelationship, employee)
    if obj:
        obj.manager_id = manager
    else:
        db.add(ReportingRelationship(employee_id=employee, manager_id=manager))
    audit(db, ctx, "reporting.updated", employee)
