from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class StrictInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TokenInput(StrictInput):
    token: str = Field(min_length=20, max_length=256)


class CodeInput(StrictInput):
    code: str = Field(min_length=1, max_length=128)


class EmailInput(StrictInput):
    email: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True)] = Field(
        pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$", max_length=254
    )


class NewPassword(TokenInput):
    password: str = Field(min_length=15, max_length=256)


class Registration(NewPassword):
    name: Annotated[str, StringConstraints(strip_whitespace=True)] = Field(
        min_length=1, max_length=160
    )


class Reauthentication(StrictInput):
    password: str = Field(min_length=1, max_length=256)
    code: str = Field(default="", max_length=128)


class InvitationInput(EmailInput):
    roles: list[
        Literal["administrator", "designer", "manager", "employee", "finance", "auditor"]
    ] = Field(min_length=1, max_length=6)


class PolicyInput(StrictInput):
    require_privileged_mfa: bool
