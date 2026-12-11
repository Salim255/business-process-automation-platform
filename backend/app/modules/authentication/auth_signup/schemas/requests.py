from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.authentication.auth_password_reset.schemas.requests import NewPassword


class Registration(NewPassword):
    name: Annotated[str, StringConstraints(strip_whitespace=True)] = Field(
        min_length=1, max_length=160
    )
