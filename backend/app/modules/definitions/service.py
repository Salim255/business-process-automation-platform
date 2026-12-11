from sqlalchemy import func, select

from app.core.errors import require
from app.infrastructure.database.models import (
    ActivityDefinition,
    FormDefinition,
    FormVersion,
    TransitionDefinition,
    WorkflowDefinition,
    WorkflowVersion,
)
from app.modules.organizations.service import audit, owned

MODELS = {
    "forms": (FormDefinition, FormVersion),
    "workflows": (WorkflowDefinition, WorkflowVersion),
}


def get_version(db, ctx, kind, key, lock=False):
    definition_model, version_model = MODELS[kind]
    query = select(version_model).where(version_model.id == key)
    if lock:
        query = query.with_for_update()
    version = db.scalar(query)
    require(version, "Version not found", 404)
    definition = owned(db, definition_model, version.definition_id, ctx.member.organization_id)
    return definition, version


def save(db, ctx, kind, data, key=None):
    ctx.demand("design.manage")
    definition_model, version_model = MODELS[kind]
    if key:
        definition, version = get_version(db, ctx, kind, key, lock=True)
        require(version.status == "draft", "Published versions are immutable", 409)
        require(version.version == data.version, "Version changed; refresh and retry", 409)
        version.version += 1
    else:
        definition = definition_model(organization_id=ctx.member.organization_id, name=data.name)
        db.add(definition)
        db.flush()
        version = version_model(definition_id=definition.id, number=1)
    if kind == "forms":
        version.schema = data.schema_.model_dump(mode="json")
    else:
        _, form = get_version(db, ctx, "forms", data.form_version_id)
        require(form.status == "published", "Select a published form version")
        version.form_version_id = form.id
        version.structure = data.structure.model_dump(mode="json")
        version.executable = data.structure.executable()
    db.add(version)
    db.flush()
    audit(db, ctx, kind + ".draft_saved", version.id)
    return definition, version


def publish(db, ctx, kind, key):
    ctx.demand("design.manage")
    definition, version = get_version(db, ctx, kind, key, lock=True)
    require(
        not definition.archived and version.status == "draft",
        "Only active drafts can be published",
        409,
    )
    if kind == "workflows":
        require(
            version.executable,
            "V0.1 executes only Start → Manager approval → End; keep other structures as drafts",
        )
        for position, activity in enumerate(version.structure["activities"]):
            db.add(
                ActivityDefinition(
                    workflow_version_id=version.id,
                    key=activity["key"],
                    kind=activity["type"],
                    label=activity["label"],
                    position=position,
                )
            )
        for link in version.structure["transitions"]:
            db.add(TransitionDefinition(workflow_version_id=version.id, **link))
    db.flush()  # Persist validated activity projections while the version is still a draft.
    version.status = "published"
    version.version += 1
    audit(db, ctx, kind + ".published", key)
    return definition, version


def revise(db, ctx, kind, key):
    ctx.demand("design.manage")
    definition, old = get_version(db, ctx, kind, key)
    # Definition lock serializes version-number allocation.
    model, vm = MODELS[kind]
    db.execute(select(model).where(model.id == definition.id).with_for_update())
    require(not definition.archived, "Definition is archived", 409)
    number = db.scalar(select(func.max(vm.number)).where(vm.definition_id == definition.id)) + 1
    kwargs = (
        {"schema": old.schema}
        if kind == "forms"
        else {
            "structure": old.structure,
            "form_version_id": old.form_version_id,
            "executable": old.executable,
        }
    )
    version = vm(definition_id=definition.id, number=number, **kwargs)
    db.add(version)
    db.flush()
    audit(db, ctx, kind + ".revision_created", version.id)
    return definition, version
