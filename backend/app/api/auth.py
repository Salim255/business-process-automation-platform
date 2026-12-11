import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.api.dependencies import Identity, identity
from app.api.schemas import Login, PasswordChange, Profile
from app.core.errors import require
from app.infrastructure.database.models import Member, MemberRole, Organization, UserPreference
from app.infrastructure.database.session import get_db, settings
from app.modules.authentication import service

router = APIRouter(prefix="/auth", tags=["authentication"])
_attempts = defaultdict(deque)
_lock = Lock()


def rate_limit(ip):
    stamp = time.monotonic()
    with _lock:
        # Bounded map and time window; deployment uses one API worker in V0.1.
        for key in list(_attempts):
            while _attempts[key] and _attempts[key][0] < stamp - 60:
                _attempts[key].popleft()
            if not _attempts[key]:
                del _attempts[key]
        require(len(_attempts) < 10000 or ip in _attempts, "Login temporarily unavailable", 429)
        q = _attempts[ip]
        require(len(q) < 20, "Too many login attempts; try again in a minute", 429)
        q.append(stamp)


def me(db, user):
    orgs = []
    for member, org in db.execute(
        select(Member, Organization).join(Organization).where(Member.user_id == user.id)
    ):
        roles = list(
            db.scalars(select(MemberRole.role_name).where(MemberRole.member_id == member.id))
        )
        orgs.append({"id": org.id, "name": org.name, "member_id": member.id, "roles": roles})
    pref = db.get(UserPreference, user.id)
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "organizations": orgs,
        "theme": pref.theme if pref else "light",
    }


@router.post("/login")
def login(data: Login, request: Request, response: Response, db: DBSession = Depends(get_db)):
    rate_limit(request.client.host if request.client else "local")
    user, token, csrf = service.login(db, data.email, data.password, settings.session_ttl_seconds)
    options = dict(
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
        max_age=settings.session_ttl_seconds if data.remember else None,
    )
    response.set_cookie("bpa_session", token, httponly=True, **options)
    response.set_cookie("bpa_csrf", csrf, httponly=False, **options)
    return me(db, user)


@router.get("/me")
def current(auth: Identity = Depends(identity), db: DBSession = Depends(get_db)):
    return me(db, auth.user)


@router.post("/logout")
def logout(response: Response, auth: Identity = Depends(identity), db: DBSession = Depends(get_db)):
    db.delete(auth.session)
    response.delete_cookie("bpa_session", path="/")
    response.delete_cookie("bpa_csrf", path="/")
    return {"message": "Logged out"}


@router.post("/password")
def password(
    data: PasswordChange,
    response: Response,
    auth: Identity = Depends(identity),
    db: DBSession = Depends(get_db),
):
    service.change_password(db, auth.user, data.old_password, data.new_password)
    response.delete_cookie("bpa_session", path="/")
    response.delete_cookie("bpa_csrf", path="/")
    return {"message": "Password changed; sign in again"}


@router.put("/profile")
def profile(data: Profile, auth: Identity = Depends(identity), db: DBSession = Depends(get_db)):
    auth.user.name = data.name
    pref = db.get(UserPreference, auth.user.id)
    if not pref:
        pref = UserPreference(user_id=auth.user.id)
        db.add(pref)
    pref.theme = data.theme
    return me(db, auth.user)
