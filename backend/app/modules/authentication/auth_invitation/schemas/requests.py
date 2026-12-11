from typing import Literal

from pydantic import Field

from app.modules.authentication.auth_shared.schemas import EmailInput


class InvitationInput(EmailInput):
    roles: list[
        Literal["administrator", "designer", "manager", "employee", "finance", "auditor"]
    ] = Field(min_length=1, max_length=6)
