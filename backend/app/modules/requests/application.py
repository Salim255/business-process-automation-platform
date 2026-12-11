"""Business use-case entry points and authorized read projections."""

from sqlalchemy import func, or_, select

from app.core.errors import require
from app.infrastructure.database.models import (
    ApprovalDecision,
    AuditEvent,
    BusinessRequest,
    Department,
    ExecutionEvent,
    Member,
    Notification,
    PurchaseRequestDetail,
    TaskAssignment,
    TaskInstance,
    User,
    WorkflowDefinition,
    WorkflowInstance,
    WorkflowVersion,
)
from app.modules.requests import service


def request_query(ctx):
    query = select(BusinessRequest).where(
        BusinessRequest.organization_id == ctx.member.organization_id
    )
    if not ctx.can("organization.read"):
        departments = select(Department.id).where(Department.manager_id == ctx.member.id)
        assigned_requests = (
            select(WorkflowInstance.request_id)
            .join(TaskInstance)
            .join(TaskAssignment)
            .where(TaskAssignment.member_id == ctx.member.id)
        )
        predicates = [
            BusinessRequest.requester_id == ctx.member.id,
            BusinessRequest.id.in_(assigned_requests),
        ]
        if ctx.can("department.read"):
            predicates.append(BusinessRequest.department_id.in_(departments))
        query = query.where(or_(*predicates))
    return query


def render_request(db, r):
    detail = db.get(PurchaseRequestDetail, r.id)
    requester = db.get(Member, r.requester_id)
    return {
        "id": r.id,
        "title": r.title,
        "description": r.description,
        "status": r.status,
        "requester_id": r.requester_id,
        "requester_name": db.get(User, requester.user_id).name,
        "department_id": r.department_id,
        "department_name": db.get(Department, r.department_id).name,
        "workflow_version_id": r.workflow_version_id,
        "amount": str(detail.amount),
        "currency": detail.currency,
        "justification": detail.justification,
        "form_values": detail.form_values,
        "submitted_at": r.submitted_at,
        "created_at": r.created_at,
        "version": r.version,
    }


def render_task(db, task):
    instance = db.get(WorkflowInstance, task.instance_id)
    request = db.get(BusinessRequest, instance.request_id)
    assignment = db.get(TaskAssignment, task.id)
    member = db.get(Member, assignment.member_id)
    decision = db.scalar(select(ApprovalDecision).where(ApprovalDecision.task_id == task.id))
    return {
        "id": task.id,
        "status": task.status,
        "title": request.title,
        "request_id": request.id,
        "instance_id": instance.id,
        "assigned_to": db.get(User, member.user_id).name,
        "assigned_at": assignment.assigned_at,
        "completed_at": task.completed_at,
        "decision": {"outcome": decision.outcome, "reason": decision.reason} if decision else None,
    }


def requests(ctx=None, db=None, q="", status="", page=1, size=20):
    query = request_query(ctx).where(BusinessRequest.title.ilike(f"%{q}%"))
    if status:
        query = query.where(BusinessRequest.status == status)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = [
        render_request(db, r)
        for r in db.scalars(
            query.order_by(BusinessRequest.created_at.desc()).offset((page - 1) * size).limit(size)
        )
    ]
    return {"items": items, "total": total, "page": page, "size": size}


def create(data, ctx=None, db=None):
    return render_request(db, service.create(db, ctx, data))


def detail(key, ctx=None, db=None):
    obj = service.visible(db, ctx, key)
    result = render_request(db, obj)
    instance = db.scalar(select(WorkflowInstance).where(WorkflowInstance.request_id == key))
    result["instance_id"] = instance.id if instance else None
    result["tasks"] = (
        [
            render_task(db, t)
            for t in db.scalars(select(TaskInstance).where(TaskInstance.instance_id == instance.id))
        ]
        if instance
        else []
    )
    return result


def submit(key, ctx=None, db=None):
    return render_request(db, service.submit(db, ctx, key))


def cancel(key, ctx=None, db=None):
    return render_request(db, service.cancel(db, ctx, key))


def tasks(ctx=None, db=None, status="", q="", page=1, size=20):
    query = (
        select(TaskInstance)
        .join(TaskAssignment)
        .join(WorkflowInstance, WorkflowInstance.id == TaskInstance.instance_id)
        .join(BusinessRequest, BusinessRequest.id == WorkflowInstance.request_id)
        .where(
            TaskAssignment.member_id == ctx.member.id,
            BusinessRequest.organization_id == ctx.member.organization_id,
            BusinessRequest.title.ilike(f"%{q}%"),
        )
    )
    if status:
        query = query.where(TaskInstance.status == status)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    return {
        "items": [
            render_task(db, t)
            for t in db.scalars(
                query.order_by(TaskInstance.created_at.desc()).offset((page - 1) * size).limit(size)
            )
        ],
        "total": total,
        "page": page,
        "size": size,
    }


def task_detail(key, ctx=None, db=None):
    task = db.get(TaskInstance, key)
    assignment = db.get(TaskAssignment, key)
    require(task and assignment and (assignment.member_id == ctx.member.id), "Task not found", 404)
    instance = db.get(WorkflowInstance, task.instance_id)
    service.visible(db, ctx, instance.request_id)
    return render_task(db, task)


def decide(key, data, ctx=None, db=None):
    return render_task(db, service.decide(db, ctx, key, data))


def executions(ctx=None, db=None, page=1, size=20):
    ids = request_query(ctx).with_only_columns(BusinessRequest.id)
    return [
        {
            "id": i.id,
            "request_id": i.request_id,
            "status": i.status,
            "outcome": i.outcome,
            "created_at": i.created_at,
        }
        for i in db.scalars(
            select(WorkflowInstance)
            .where(WorkflowInstance.request_id.in_(ids))
            .order_by(WorkflowInstance.created_at.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
    ]


def execution(key, ctx=None, db=None):
    instance = db.get(WorkflowInstance, key)
    require(instance, "Execution not found", 404)
    service.visible(db, ctx, instance.request_id)
    events = db.scalars(
        select(ExecutionEvent)
        .where(ExecutionEvent.instance_id == key)
        .order_by(ExecutionEvent.created_at, ExecutionEvent.id)
    )
    return {
        "id": key,
        "status": instance.status,
        "outcome": instance.outcome,
        "request_id": instance.request_id,
        "events": [
            {
                "id": e.id,
                "event_type": e.event_type,
                "created_at": e.created_at,
                "actor_id": e.actor_id,
                "correlation_id": e.correlation_id,
                "entity_id": e.entity_id,
                "details": e.details,
            }
            for e in events
        ],
    }


def notifications(ctx=None, db=None, page=1, size=30):
    return [
        {
            "id": n.id,
            "message": n.message,
            "request_id": n.request_id,
            "read": n.read,
            "created_at": n.created_at,
        }
        for n in db.scalars(
            select(Notification)
            .where(Notification.member_id == ctx.member.id)
            .order_by(Notification.created_at.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
    ]


def read(key, ctx=None, db=None):
    obj = db.get(Notification, key)
    require(obj and obj.member_id == ctx.member.id, "Notification not found", 404)
    obj.read = True
    return {"message": "Marked as read"}


def audit(ctx=None, db=None, page=1, size=30):
    ctx.demand("audit.read")
    return [
        {
            "id": a.id,
            "event_type": a.event_type,
            "entity_id": a.entity_id,
            "actor_id": a.actor_id,
            "created_at": a.created_at,
            "correlation_id": a.correlation_id,
        }
        for a in db.scalars(
            select(AuditEvent)
            .where(AuditEvent.organization_id == ctx.member.organization_id)
            .order_by(AuditEvent.created_at.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
    ]


def dashboard(ctx=None, db=None):
    visible_requests = request_query(ctx).subquery()
    status_counts = dict(
        db.execute(
            select(visible_requests.c.status, func.count()).group_by(visible_requests.c.status)
        ).all()
    )
    counts = {s: status_counts.get(s, 0) for s in ("draft", "under_review", "approved", "rejected")}
    query = (
        select(func.count())
        .select_from(TaskInstance)
        .join(TaskAssignment)
        .where(TaskAssignment.member_id == ctx.member.id, TaskInstance.status == "pending")
    )
    counts["pending_tasks"] = db.scalar(query)
    counts["submitted_requests"] = db.scalar(
        select(func.count())
        .select_from(visible_requests)
        .where(visible_requests.c.submitted_at.is_not(None))
    )
    counts["cancelled_submitted"] = db.scalar(
        select(func.count())
        .select_from(visible_requests)
        .where(
            visible_requests.c.submitted_at.is_not(None), visible_requests.c.status == "cancelled"
        )
    )
    if ctx.can("organization.read"):
        counts["active_users"] = db.scalar(
            select(func.count())
            .select_from(Member)
            .join(User)
            .where(Member.organization_id == ctx.member.organization_id, User.active.is_(True))
        )
        counts["departments"] = db.scalar(
            select(func.count())
            .select_from(Department)
            .where(Department.organization_id == ctx.member.organization_id)
        )
        counts["published_workflows"] = db.scalar(
            select(func.count())
            .select_from(WorkflowDefinition)
            .where(
                WorkflowDefinition.organization_id == ctx.member.organization_id,
                WorkflowDefinition.archived.is_(False),
                WorkflowDefinition.id.in_(
                    select(WorkflowVersion.definition_id).where(
                        WorkflowVersion.status == "published"
                    )
                ),
            )
        )
        counts["pending_approvals"] = counts["under_review"]
    recent = list(
        db.scalars(request_query(ctx).order_by(BusinessRequest.created_at.desc()).limit(6))
    )
    return {
        "counts": counts,
        "scope": "organization"
        if ctx.can("organization.read")
        else "department"
        if ctx.can("department.read")
        else "personal",
        "recent": [render_request(db, r) for r in recent],
    }


def edit_request(key, data, ctx=None, db=None):
    return render_request(db, service.edit_draft(db, ctx, key, data, data.version))
