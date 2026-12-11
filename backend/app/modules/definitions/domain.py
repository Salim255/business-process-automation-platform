from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.errors import require


class FormField(BaseModel):
    model_config = ConfigDict(extra="forbid")
    key: str = Field(pattern=r"^[a-z][a-z0-9_]{0,59}$")
    label: str = Field(min_length=1, max_length=160)
    type: Literal["short_text", "long_text", "integer", "decimal", "date", "boolean", "select"]
    required: bool = False
    minimum: Decimal | None = None
    maximum: Decimal | None = None
    max_length: int = Field(default=2000, ge=1, le=10000)
    options: list[str] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def check(self):
        require(
            self.minimum is None or self.maximum is None or self.minimum <= self.maximum,
            "Minimum must not exceed maximum",
        )
        require(self.type != "select" or bool(self.options), "Selections need allowed values")
        require(len(self.options) == len(set(self.options)), "Selection options must be unique")
        return self


class FormSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fields: list[FormField] = Field(max_length=60)

    @model_validator(mode="after")
    def unique(self):
        require(len({f.key for f in self.fields}) == len(self.fields), "Duplicate field keys")
        return self


class Activity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    key: str = Field(pattern=r"^[a-z][a-z0-9_]{0,59}$")
    type: Literal["start", "human_task", "approval", "end"]
    label: str = Field(min_length=1, max_length=160)
    assignee: Literal["department_manager"] | None = None


class Transition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: str
    target: str


class WorkflowSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")
    activities: list[Activity] = Field(min_length=2, max_length=60)
    transitions: list[Transition] = Field(max_length=100)

    @model_validator(mode="after")
    def structural(self):
        keys = {a.key for a in self.activities}
        require(len(keys) == len(self.activities), "Activity identifiers must be unique")
        require(sum(a.type == "start" for a in self.activities) == 1, "Exactly one start required")
        require(any(a.type == "end" for a in self.activities), "An end activity is required")
        require(
            all(t.source in keys and t.target in keys for t in self.transitions),
            "Transition endpoints must exist",
        )
        require(
            len({(t.source, t.target) for t in self.transitions}) == len(self.transitions),
            "Duplicate transitions",
        )
        require(
            all(a.assignee for a in self.activities if a.type in ("human_task", "approval")),
            "Human activities require department_manager assignment",
        )
        return self

    def executable(self):
        # Only the fixed purchase template is supported; other valid structures remain drafts.
        return [a.type for a in self.activities] == ["start", "approval", "end"] and [
            (t.source, t.target) for t in self.transitions
        ] == [
            (self.activities[0].key, self.activities[1].key),
            (self.activities[1].key, self.activities[2].key),
        ]


def validate_values(schema: dict, values: dict):
    fields = FormSchema.model_validate(schema).fields
    require(not (set(values) - {f.key for f in fields}), "Unknown form fields")
    normalized = {}
    for f in fields:
        v = values.get(f.key)
        if v is None or v == "":
            require(not f.required, f"{f.label} is required")
            continue
        if f.type in ("short_text", "long_text", "select", "date"):
            require(isinstance(v, str) and len(v) <= f.max_length, f"Invalid {f.label}")
            if f.type == "select":
                require(v in f.options, f"Invalid selection for {f.label}")
            if f.type == "date":
                try:
                    date.fromisoformat(v)
                except ValueError:
                    require(False, f"Invalid date for {f.label}")
        elif f.type == "boolean":
            require(isinstance(v, bool), f"{f.label} must be true or false")
        else:
            require(not isinstance(v, bool), f"Invalid number for {f.label}")
            try:
                num = Decimal(str(v))
                require(num.is_finite(), f"Invalid number for {f.label}")
            except (InvalidOperation, ValueError):
                require(False, f"Invalid number for {f.label}")
            require(
                f.type != "integer" or num == num.to_integral_value(), f"{f.label} must be integer"
            )
            require(f.minimum is None or num >= f.minimum, f"{f.label} is below minimum")
            require(f.maximum is None or num <= f.maximum, f"{f.label} is above maximum")
            v = str(num) if f.type == "decimal" else int(num)
        normalized[f.key] = v
    return normalized
