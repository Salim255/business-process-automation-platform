from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session as DBSession
from app.api.dependencies import context, Context
from app.api.schemas import PurchaseInput, Decision
from app.infrastructure.database.session import get_db
from app.infrastructure.database.models import (BusinessRequest, PurchaseRequestDetail, Department, User,
    Member, TaskInstance, TaskAssignment, ApprovalDecision, WorkflowInstance, ExecutionEvent,
    Notification, AuditEvent, WorkflowVersion, WorkflowDefinition)
from app.modules.requests import service
from app.core.errors import require

router = APIRouter(tags=["business"])

def request_query(ctx):
    query = select(BusinessRequest).where(BusinessRequest.organization_id == ctx.member.organization_id)
    if not ctx.can("organization.read"):
        departments = select(Department.id).where(Department.manager_id == ctx.member.id)
        assigned_requests = select(WorkflowInstance.request_id).join(TaskInstance).join(TaskAssignment).where(TaskAssignment.member_id == ctx.member.id)
        predicates = [BusinessRequest.requester_id == ctx.member.id, BusinessRequest.id.in_(assigned_requests)]
        if ctx.can("department.read"):
            predicates.append(BusinessRequest.department_id.in_(departments))
        query = query.where(or_(*predicates))
    return query

def render_request(db, r):
    detail = db.get(PurchaseRequestDetail, r.id)
    requester = db.get(Member, r.requester_id)
    return {"id": r.id, "title": r.title, "description": r.description, "status": r.status,
        "requester_id": r.requester_id, "requester_name": db.get(User, requester.user_id).name,
        "department_id": r.department_id, "department_name": db.get(Department, r.department_id).name,
        "workflow_version_id": r.workflow_version_id, "amount": str(detail.amount), "currency": detail.currency,
        "justification": detail.justification, "form_values": detail.form_values,
        "submitted_at": r.submitted_at, "created_at": r.created_at, "version": r.version}

def render_task(db, task):
    instance = db.get(WorkflowInstance, task.instance_id)
    request = db.get(BusinessRequest, instance.request_id)
    assignment = db.get(TaskAssignment, task.id)
    member = db.get(Member, assignment.member_id)
    decision = db.scalar(select(ApprovalDecision).where(ApprovalDecision.task_id == task.id))
    return {"id": task.id, "status": task.status, "title": request.title, "request_id": request.id,
        "instance_id": instance.id, "assigned_to": db.get(User, member.user_id).name,
        "assigned_at": assignment.assigned_at, "completed_at": task.completed_at,
        "decision": {"outcome": decision.outcome, "reason": decision.reason} if decision else None}

@router.get("/requests")
def requests(ctx: Context = Depends(context), db: DBSession = Depends(get_db), q: str = "", status: str = "", page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100)):
    query = request_query(ctx).where(BusinessRequest.title.ilike(f"%{q}%"))
    if status:
        query = query.where(BusinessRequest.status == status)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = [render_request(db, r) for r in db.scalars(query.order_by(BusinessRequest.created_at.desc()).offset((page-1)*size).limit(size))]
    return {"items": items, "total": total, "page": page, "size": size}

@router.post("/requests", status_code=201)
def create(data: PurchaseInput, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return render_request(db, service.create(db, ctx, data))

@router.get("/requests/{key}")
def detail(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    obj = service.visible(db, ctx, key)
    result = render_request(db, obj)
    instance = db.scalar(select(WorkflowInstance).where(WorkflowInstance.request_id == key))
    result["instance_id"] = instance.id if instance else None
    result["tasks"] = [render_task(db, t) for t in db.scalars(select(TaskInstance).where(TaskInstance.instance_id == instance.id))] if instance else []
    return result

@router.post("/requests/{key}/submit")
def submit(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return render_request(db, service.submit(db, ctx, key))

@router.post("/requests/{key}/cancel")
def cancel(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return render_request(db, service.cancel(db, ctx, key))

@router.get("/tasks")
def tasks(ctx: Context = Depends(context), db: DBSession = Depends(get_db), status: str = "", q: str = "", page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100)):
    query = select(TaskInstance).join(TaskAssignment).join(WorkflowInstance, WorkflowInstance.id == TaskInstance.instance_id).join(BusinessRequest, BusinessRequest.id == WorkflowInstance.request_id).where(TaskAssignment.member_id == ctx.member.id, BusinessRequest.organization_id == ctx.member.organization_id, BusinessRequest.title.ilike(f"%{q}%"))
    if status:
        query = query.where(TaskInstance.status == status)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    return {"items": [render_task(db, t) for t in db.scalars(query.order_by(TaskInstance.created_at.desc()).offset((page-1)*size).limit(size))], "total": total, "page": page, "size": size}

@router.get("/tasks/{key}")
def task_detail(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    task = db.get(TaskInstance, key)
    assignment = db.get(TaskAssignment, key)
    require(task and assignment and assignment.member_id == ctx.member.id, "Task not found", 404)
    instance = db.get(WorkflowInstance, task.instance_id)
    service.visible(db, ctx, instance.request_id)
    return render_task(db, task)

@router.post("/tasks/{key}/decisions")
def decide(key: UUID, data: Decision, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    return render_task(db, service.decide(db, ctx, key, data))

@router.get("/executions")
def executions(ctx: Context = Depends(context), db: DBSession = Depends(get_db), page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100)):
    ids = request_query(ctx).with_only_columns(BusinessRequest.id)
    return [{"id": i.id, "request_id": i.request_id, "status": i.status, "outcome": i.outcome,
             "created_at": i.created_at} for i in db.scalars(select(WorkflowInstance).where(WorkflowInstance.request_id.in_(ids)).order_by(WorkflowInstance.created_at.desc()).offset((page-1)*size).limit(size))]

@router.get("/executions/{key}")
def execution(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    instance = db.get(WorkflowInstance, key)
    require(instance, "Execution not found", 404)
    service.visible(db, ctx, instance.request_id)
    events = db.scalars(select(ExecutionEvent).where(ExecutionEvent.instance_id == key).order_by(ExecutionEvent.created_at, ExecutionEvent.id))
    return {"id": key, "status": instance.status, "outcome": instance.outcome,
        "request_id": instance.request_id, "events": [{"id": e.id, "event_type": e.event_type,
        "created_at": e.created_at, "actor_id": e.actor_id, "correlation_id": e.correlation_id,
        "entity_id": e.entity_id, "details": e.details} for e in events]}

@router.get("/notifications")
def notifications(ctx: Context = Depends(context), db: DBSession = Depends(get_db), page: int = Query(1, ge=1), size: int = Query(30, ge=1, le=100)):
    return [{"id": n.id, "message": n.message, "request_id": n.request_id, "read": n.read,
             "created_at": n.created_at} for n in db.scalars(select(Notification).where(Notification.member_id == ctx.member.id).order_by(Notification.created_at.desc()).offset((page-1)*size).limit(size))]

@router.post("/notifications/{key}/read")
def read(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    obj = db.get(Notification, key)
    require(obj and obj.member_id == ctx.member.id, "Notification not found", 404)
    obj.read = True
    return {"message": "Marked as read"}

@router.get("/audit")
def audit(ctx: Context = Depends(context), db: DBSession = Depends(get_db), page: int = Query(1, ge=1), size: int = Query(30, ge=1, le=100)):
    ctx.demand("audit.read")
    return [{"id": a.id, "event_type": a.event_type, "entity_id": a.entity_id, "actor_id": a.actor_id,
        "created_at": a.created_at, "correlation_id": a.correlation_id} for a in db.scalars(select(AuditEvent).where(AuditEvent.organization_id == ctx.member.organization_id).order_by(AuditEvent.created_at.desc()).offset((page-1)*size).limit(size))]

@router.get("/dashboard")
def dashboard(ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
    requests = list(db.scalars(request_query(ctx)))
    counts = {s: sum(r.status == s for r in requests) for s in ("draft", "under_review", "approved", "rejected")}
    query = select(func.count()).select_from(TaskInstance).join(TaskAssignment).where(TaskAssignment.member_id == ctx.member.id, TaskInstance.status == "pending")
    counts["pending_tasks"] = db.scalar(query)
    counts["submitted_requests"] = sum(r.status != "draft" for r in requests)
    if ctx.can("organization.read"):
        counts["active_users"] = db.scalar(select(func.count()).select_from(Member).join(User).where(Member.organization_id == ctx.member.organization_id, User.active.is_(True)))
        counts["departments"] = db.scalar(select(func.count()).select_from(Department).where(Department.organization_id == ctx.member.organization_id))
        counts["published_workflows"] = db.scalar(select(func.count()).select_from(WorkflowDefinition).where(WorkflowDefinition.organization_id == ctx.member.organization_id, WorkflowDefinition.archived.is_(False), WorkflowDefinition.id.in_(select(WorkflowVersion.definition_id).where(WorkflowVersion.status == "published"))))
        counts["pending_approvals"] = counts["under_review"]
    recent = sorted(requests, key=lambda r: r.created_at, reverse=True)[:6]
    return {"counts": counts, "scope": "organization" if ctx.can("organization.read") else "department" if ctx.can("department.read") else "personal",
        "recent": [render_request(db, r) for r in recent]}
