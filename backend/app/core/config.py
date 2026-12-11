from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
    database_url: str = Field(pattern=r"^postgresql\+psycopg://")
    app_env: str = "development"
    session_ttl_seconds: int = Field(default=28800, ge=60, le=2592000)
    cookie_secure: bool = False

    @model_validator(mode="after")
    def production_cookies(self):
        if self.app_env == "production" and not self.cookie_secure:
            raise ValueError("Production requires COOKIE_SECURE=true")
        return self
