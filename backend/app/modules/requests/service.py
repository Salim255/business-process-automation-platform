import uuid

from sqlalchemy import select

from app.core.errors import require
from app.infrastructure.database.models import (
    ApprovalDecision,
    BusinessRequest,
    Department,
    DepartmentMembership,
    ExecutionEvent,
    FormSubmission,
    FormVersion,
    Notification,
    PurchaseRequestDetail,
    RequestStatusHistory,
    TaskAssignment,
    TaskInstance,
    WorkflowDefinition,
    WorkflowInstance,
    WorkflowVersion,
    now,
)
from app.modules.authorization.authz_access.policies import may_read_request
from app.modules.definitions.domain import validate_values
from app.modules.organizations.service import audit, manager_eligible, owned
from app.modules.requests.domain import decision_allowed, transition


def status(db, request, actor, target):
    request.status = transition(request.status, target)
    request.version += 1
    db.add(RequestStatusHistory(request_id=request.id, actor_id=actor, status=target))


def event(db, ctx, instance, kind, entity, correlation, details=None):
    db.add(
        ExecutionEvent(
            organization_id=ctx.member.organization_id,
            instance_id=instance.id,
            actor_id=ctx.member.id,
            event_type=kind,
            entity_id=entity,
            correlation_id=correlation,
            details=details or {},
        )
    )


def visible(db, ctx, key, lock=False):
    stmt = select(BusinessRequest).where(
        BusinessRequest.id == key, BusinessRequest.organization_id == ctx.member.organization_id
    )
    if lock:
        stmt = stmt.with_for_update()
    obj = db.scalar(stmt)
    require(obj, "Request not found", 404)
    assigned = db.scalar(
        select(TaskAssignment.task_id)
        .join(TaskInstance, TaskInstance.id == TaskAssignment.task_id)
        .join(WorkflowInstance, WorkflowInstance.id == TaskInstance.instance_id)
        .where(WorkflowInstance.request_id == key, TaskAssignment.member_id == ctx.member.id)
    )
    department = db.get(Department, obj.department_id)
    require(
        may_read_request(
            actor_organization=ctx.member.organization_id,
            resource_organization=obj.organization_id,
            owner=obj.requester_id == ctx.member.id,
            organization_reader=ctx.can("organization.read"),
            assignee=bool(assigned),
            department_manager=ctx.can("department.read")
            and department.manager_id == ctx.member.id,
        ),
        "Request not found",
        404,
    )
    return obj


def create(db, ctx, data):
    org = ctx.member.organization_id
    dep = owned(db, Department, data.department_id, org)
    require(
        db.get(DepartmentMembership, (dep.id, ctx.member.id)),
        "Join this department before creating a request",
    )
    workflow = db.get(WorkflowVersion, data.workflow_version_id)
    definition = owned(db, WorkflowDefinition, workflow.definition_id, org) if workflow else None
    require(
        workflow
        and definition
        and workflow.status == "published"
        and workflow.executable
        and not definition.archived,
        "Select a published executable purchase workflow",
    )
    obj = BusinessRequest(
        organization_id=org,
        requester_id=ctx.member.id,
        department_id=dep.id,
        workflow_version_id=workflow.id,
        title=data.title,
        description=data.description,
    )
    db.add(obj)
    db.flush()
    db.add(
        PurchaseRequestDetail(
            request_id=obj.id,
            amount=data.amount,
            currency=data.currency,
            justification=data.justification,
            form_values=data.form_values,
        )
    )
    db.add(RequestStatusHistory(request_id=obj.id, actor_id=ctx.member.id, status="draft"))
    audit(db, ctx, "request.created", obj.id)
    db.flush()
    return obj


def submit(db, ctx, key):
    obj = visible(db, ctx, key, lock=True)
    require(obj.requester_id == ctx.member.id, "Only the requester can submit", 403)
    require(obj.status == "draft", "Only a draft can be submitted", 409)
    dep = db.get(Department, obj.department_id)
    require(dep.manager_id, "No eligible department manager is configured")
    manager_eligible(db, dep.manager_id, ctx.member.organization_id)
    require(
        dep.manager_id != obj.requester_id,
        "Self-approval is prohibited; configure another department manager",
    )
    version = db.get(WorkflowVersion, obj.workflow_version_id)
    definition = db.get(WorkflowDefinition, version.definition_id)
    require(
        version.status == "published" and version.executable and not definition.archived,
        "Workflow is no longer available",
    )
    form = db.get(FormVersion, version.form_version_id)
    detail = db.get(PurchaseRequestDetail, key)
    values = validate_values(form.schema, detail.form_values)
    submission = FormSubmission(form_version_id=form.id, member_id=ctx.member.id, values=values)
    db.add(submission)
    db.flush()
    obj.form_submission_id = submission.id
    obj.submitted_at = now()
    status(db, obj, ctx.member.id, "submitted")
    instance = WorkflowInstance(request_id=obj.id, workflow_version_id=version.id)
    db.add(instance)
    db.flush()
    approval = next(a for a in version.structure["activities"] if a["type"] == "approval")
    task = TaskInstance(instance_id=instance.id, activity_key=approval["key"])
    db.add(task)
    db.flush()
    db.add(TaskAssignment(task_id=task.id, member_id=dep.manager_id))
    status(db, obj, ctx.member.id, "under_review")
    correlation = uuid.uuid4()
    for kind, entity in [
        ("request.submitted", obj.id),
        ("workflow.started", instance.id),
        ("task.created", task.id),
        ("task.assigned", task.id),
    ]:
        event(db, ctx, instance, kind, entity, correlation)
    db.add(
        Notification(
            member_id=dep.manager_id, request_id=obj.id, message=f"Approval required: {obj.title}"
        )
    )
    audit(db, ctx, "request.submitted", obj.id)
    db.flush()
    return obj


def decide(db, ctx, key, data):
    task = db.scalar(select(TaskInstance).where(TaskInstance.id == key).with_for_update())
    require(task, "Task not found", 404)
    instance = db.get(WorkflowInstance, task.instance_id)
    request = db.scalar(
        select(BusinessRequest).where(BusinessRequest.id == instance.request_id).with_for_update()
    )
    require(request.organization_id == ctx.member.organization_id, "Task not found", 404)
    assignment = db.get(TaskAssignment, key)
    decision_allowed(
        task.status,
        request.requester_id,
        assignment.member_id,
        ctx.member.id,
        data.outcome,
        data.reason,
    )
    db.add(
        ApprovalDecision(
            task_id=key, member_id=ctx.member.id, outcome=data.outcome, reason=data.reason
        )
    )
    task.status, task.completed_at = "completed", now()
    task.version += 1
    status(db, request, ctx.member.id, data.outcome)
    instance.status, instance.outcome = "completed", data.outcome
    correlation = uuid.uuid4()
    for kind, entity in [
        ("approval." + data.outcome, task.id),
        ("task.completed", task.id),
        ("request." + data.outcome, request.id),
        ("workflow.completed", instance.id),
    ]:
        event(
            db,
            ctx,
            instance,
            kind,
            entity,
            correlation,
            {"outcome": data.outcome, "reason": data.reason}
            if kind.startswith("approval")
            else None,
        )
    db.add(
        Notification(
            member_id=request.requester_id,
            request_id=request.id,
            message=f"Request {data.outcome}: {request.title}",
        )
    )
    audit(db, ctx, "approval." + data.outcome, task.id)
    db.flush()
    return task


def cancel(db, ctx, key):
    # Lock task before request to match the approval lock order.
    instance = db.scalar(select(WorkflowInstance).where(WorkflowInstance.request_id == key))
    tasks = (
        list(
            db.scalars(
                select(TaskInstance)
                .where(TaskInstance.instance_id == instance.id)
                .with_for_update()
            )
        )
        if instance
        else []
    )
    obj = visible(db, ctx, key, lock=True)
    require(obj.requester_id == ctx.member.id, "Only the requester can cancel", 403)
    status(db, obj, ctx.member.id, "cancelled")
    if instance:
        instance.status, instance.outcome = "completed", "cancelled"
        for task in tasks:
            task.status, task.completed_at = "cancelled", now()
        event(db, ctx, instance, "request.cancelled", obj.id, uuid.uuid4())
    audit(db, ctx, "request.cancelled", obj.id)
    return obj


def edit_draft(db, ctx, key, data, expected_version):
    obj = visible(db, ctx, key, lock=True)
    require(obj.requester_id == ctx.member.id, "Only the requester can edit", 403)
    require(obj.status == "draft", "Only drafts can be edited", 409)
    require(obj.version == expected_version, "Request changed; refresh and retry", 409)
    dep = owned(db, Department, data.department_id, ctx.member.organization_id)
    require(db.get(DepartmentMembership, (dep.id, ctx.member.id)), "Join this department first")
    version = db.get(WorkflowVersion, data.workflow_version_id)
    definition = (
        owned(db, WorkflowDefinition, version.definition_id, ctx.member.organization_id)
        if version
        else None
    )
    require(
        version
        and definition
        and version.status == "published"
        and version.executable
        and not definition.archived,
        "Select a published executable workflow",
    )
    obj.title, obj.description = data.title, data.description
    obj.department_id, obj.workflow_version_id = dep.id, version.id
    obj.version += 1
    detail = db.get(PurchaseRequestDetail, key)
    detail.amount, detail.currency = data.amount, data.currency
    detail.justification, detail.form_values = data.justification, data.form_values
    audit(db, ctx, "request.draft_updated", key)
    db.flush()
    return obj
