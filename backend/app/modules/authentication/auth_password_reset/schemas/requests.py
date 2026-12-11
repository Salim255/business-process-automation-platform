from pydantic import Field

from app.modules.authentication.auth_shared.schemas import TokenInput


class NewPassword(TokenInput):
    password: str = Field(min_length=15, max_length=256)
