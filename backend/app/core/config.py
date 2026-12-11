from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
    database_url: str = Field(pattern=r"^postgresql\+psycopg://")
    app_env: Literal["development", "test", "production"] = "development"
    session_ttl_seconds: int = Field(default=28800, ge=60, le=2592000)
    cookie_secure: bool = False
    session_idle_seconds: int = Field(default=1800, ge=60, le=86400)
    remember_ttl_seconds: int = Field(default=2592000, ge=60, le=2592000)
    session_rotation_seconds: int = Field(default=1800, ge=60, le=86400)
    recent_auth_seconds: int = Field(default=600, ge=60, le=1800)
    auth_key_file: Path | None = None
    allowed_origins: list[str] = [
        "http://127.0.0.1:4203",
        "http://localhost:4203",
        "http://127.0.0.1:8003",
    ]
    allowed_hosts: list[str] = ["127.0.0.1", "localhost", "testserver"]
    max_request_bytes: int = Field(default=1048576, ge=1024, le=10485760)
    security_retention_days: int = Field(default=90, ge=1, le=3650)
    development_email_preview: bool = False

    @model_validator(mode="after")
    def production_cookies(self):
        if self.app_env == "production" and not self.cookie_secure:
            raise ValueError("Production requires COOKIE_SECURE=true")
        if self.app_env == "production":
            if self.development_email_preview:
                raise ValueError("Development email inspection is forbidden in production")
            if not self.auth_key_file or not all(
                origin.startswith("https://") for origin in self.allowed_origins
            ):
                raise ValueError("Production requires an external auth key file and HTTPS origins")
        if "*" in self.allowed_origins or "*" in self.allowed_hosts:
            raise ValueError("Explicit origin and host allowlists are required")
        return self
