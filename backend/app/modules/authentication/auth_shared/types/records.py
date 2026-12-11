from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass
class Account:
    id: UUID
    email: str
    name: str
    password_hash: str
    active: bool
    failed_logins: int = 0
    locked_until: datetime | None = None
    email_verified: bool = False


@dataclass
class BrowserSession:
    id: UUID
    user_id: UUID
    token_hash: str
    csrf_hash: str
    created_at: datetime
    expires_at: datetime
    last_seen_at: datetime
    authenticated_at: datetime
    rotated_at: datetime
    revoked_at: datetime | None = None
    remember: bool = False
    mfa_verified: bool = False
    device_label: str = "Unknown browser"


@dataclass
class Challenge:
    id: UUID
    user_id: UUID
    token_hash: str
    csrf_hash: str
    purpose: str
    expires_at: datetime
    consumed_at: datetime | None = None
    attempts: int = 0
    remember: bool = False


@dataclass
class Grant:
    id: UUID
    email: str
    token_hash: str
    expires_at: datetime
    user_id: UUID | None = None
    organization_id: UUID | None = None
    issuer_id: UUID | None = None
    consumed_at: datetime | None = None
    revoked_at: datetime | None = None
    roles: list[str] = field(default_factory=list)


@dataclass
class MfaSecret:
    user_id: UUID
    encrypted_secret: str
    enabled: bool = False
    last_timecode: int = -1
    enrollment_expires_at: datetime | None = None


@dataclass(frozen=True)
class SessionIssue:
    session: BrowserSession
    token: str = field(repr=False)
    csrf: str = field(repr=False)


@dataclass(frozen=True)
class LoginResult:
    user: dict | None = None
    session: SessionIssue | None = None
    challenge: Challenge | None = None
    challenge_token: str | None = field(default=None, repr=False)
    challenge_csrf: str | None = field(default=None, repr=False)


@dataclass(frozen=True)
class Identity:
    user: Account
    session: BrowserSession
