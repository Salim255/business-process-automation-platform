from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.api.dependencies import Context, context
from app.api.schemas import FormInput, WorkflowInput
from app.infrastructure.database.session import get_db
from app.modules.definitions import service
from app.modules.organizations.service import audit, owned

router = APIRouter(tags=["definitions"])


def render(definition, version):
    obj = {
        "id": definition.id,
        "name": definition.name,
        "archived": definition.archived,
        "version_id": version.id,
        "number": version.number,
        "status": version.status,
        "version": version.version,
    }
    if hasattr(version, "schema"):
        obj["schema"] = version.schema
    else:
        obj.update(
            structure=version.structure,
            form_version_id=version.form_version_id,
            executable=version.executable,
        )
    return obj


def register(kind, schema):
    model, vm = service.MODELS[kind]

    def listing(
        ctx: Context = Depends(context),
        db: DBSession = Depends(get_db),
        page: int = Query(1, ge=1),
        size: int = Query(50, ge=1, le=100),
    ):
        rows = db.execute(
            select(model, vm)
            .join(vm, vm.definition_id == model.id)
            .where(model.organization_id == ctx.member.organization_id)
            .order_by(model.created_at.desc(), vm.number.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
        return [render(d, v) for d, v in rows]

    def detail(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
        return render(*service.get_version(db, ctx, kind, key))

    def versions(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
        definition = owned(db, model, key, ctx.member.organization_id)
        return [
            render(definition, v)
            for v in db.scalars(
                select(vm).where(vm.definition_id == key).order_by(vm.number.desc())
            )
        ]

    def create(data, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
        return render(*service.save(db, ctx, kind, data))

    create.__annotations__["data"] = schema

    def edit(key: UUID, data, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
        return render(*service.save(db, ctx, kind, data, key))

    edit.__annotations__["data"] = schema

    def publish(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
        return render(*service.publish(db, ctx, kind, key))

    def revise(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
        return render(*service.revise(db, ctx, kind, key))

    def archive(key: UUID, ctx: Context = Depends(context), db: DBSession = Depends(get_db)):
        ctx.demand("design.manage")
        definition = owned(db, model, key, ctx.member.organization_id)
        definition.archived = True
        audit(db, ctx, kind + ".archived", key)
        return {"message": "Definition archived"}

    for path, endpoint, methods in [
        ("", listing, ["GET"]),
        ("", create, ["POST"]),
        ("/{key}", detail, ["GET"]),
        ("/{key}", edit, ["PUT"]),
        ("/{key}/versions", versions, ["GET"]),
        ("/{key}/publish", publish, ["POST"]),
        ("/{key}/revise", revise, ["POST"]),
        ("/{key}/archive", archive, ["POST"]),
    ]:
        router.add_api_route(
            "/" + kind + path, endpoint, methods=methods, name=kind + "_" + endpoint.__name__
        )


register("forms", FormInput)
register("workflows", WorkflowInput)
