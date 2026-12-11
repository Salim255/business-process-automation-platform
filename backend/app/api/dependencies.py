import hmac
import uuid
from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.core.errors import require
from app.infrastructure.database.models import (
    Member,
    MemberRole,
    RolePermission,
    Session,
    User,
    now,
)
from app.infrastructure.database.session import get_db
from app.modules.authentication.service import digest


@dataclass
class Identity:
    user: User
    session: Session


@dataclass
class Context:
    user: User
    member: Member
    permissions: set[str]

    def can(self, permission):
        return permission in self.permissions

    def demand(self, permission):
        require(self.can(permission), "Permission denied", 403)


def identity(request: Request, db: DBSession = Depends(get_db)):
    token = request.cookies.get("bpa_session", "")
    session = db.scalar(select(Session).where(Session.token_hash == digest(token)))
    user = db.get(User, session.user_id) if session else None
    require(
        session and session.expires_at > now() and user and user.active,
        "Authentication required",
        401,
    )
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        csrf = request.headers.get("X-CSRF-Token", "")
        require(
            bool(csrf) and hmac.compare_digest(digest(csrf), session.csrf_hash),
            "CSRF validation failed",
            403,
        )
    return Identity(user, session)


def context(request: Request, auth: Identity = Depends(identity), db: DBSession = Depends(get_db)):
    try:
        org_id = uuid.UUID(request.headers.get("X-Organization-ID", ""))
    except ValueError:
        require(False, "Select an organization", 400)
    member = db.scalar(
        select(Member).where(Member.user_id == auth.user.id, Member.organization_id == org_id)
    )
    require(member, "Organization access denied", 403)
    permissions = set(
        db.scalars(
            select(RolePermission.permission_name)
            .join(MemberRole, MemberRole.role_name == RolePermission.role_name)
            .where(MemberRole.member_id == member.id)
        )
    )
    return Context(auth.user, member, permissions)
