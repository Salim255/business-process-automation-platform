from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.modules.definitions.domain import FormSchema, WorkflowSchema


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Login(Input):
    email: str = Field(min_length=3, max_length=254)
    password: Annotated[str, StringConstraints(strip_whitespace=False)] = Field(
        min_length=1, max_length=256
    )
    remember: bool = False


class PasswordChange(Input):
    old_password: Annotated[str, StringConstraints(strip_whitespace=False)] = Field(max_length=256)
    new_password: Annotated[str, StringConstraints(strip_whitespace=False)] = Field(
        min_length=12, max_length=256
    )


class UserCreate(Input):
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$", max_length=254)
    name: str = Field(min_length=1, max_length=160)
    password: Annotated[str, StringConstraints(strip_whitespace=False)] = Field(
        min_length=12, max_length=256
    )
    roles: list[
        Literal["administrator", "designer", "manager", "employee", "finance", "auditor"]
    ] = Field(min_length=1)


class UserUpdate(Input):
    active: bool


class RolesUpdate(Input):
    roles: list[
        Literal["administrator", "designer", "manager", "employee", "finance", "auditor"]
    ] = Field(min_length=1)


class Name(Input):
    name: str = Field(min_length=1, max_length=160)


class DepartmentInput(Name):
    parent_id: UUID | None = None
    manager_id: UUID | None = None
    version: int = 1


class Membership(Input):
    member_id: UUID


class Reporting(Input):
    employee_id: UUID
    manager_id: UUID


class FormInput(Name):
    schema_: FormSchema = Field(alias="schema")
    version: int = 1


class WorkflowInput(Name):
    form_version_id: UUID
    structure: WorkflowSchema
    version: int = 1


class PurchaseInput(Input):
    department_id: UUID
    workflow_version_id: UUID
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10000)
    amount: Decimal = Field(gt=0, max_digits=16, decimal_places=2)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    justification: str = Field(min_length=1, max_length=10000)
    form_values: dict = Field(default_factory=dict)


class Decision(Input):
    outcome: Literal["approved", "rejected"]
    reason: str = Field(default="", max_length=2000)


class Profile(Input):
    name: str = Field(min_length=1, max_length=160)
    theme: Literal["light", "dark"] = "light"


class PurchaseUpdate(PurchaseInput):
    version: int = Field(ge=1)
