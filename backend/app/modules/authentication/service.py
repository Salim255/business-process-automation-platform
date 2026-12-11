import hashlib
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import delete, select

from app.core.errors import BusinessError, require
from app.infrastructure.database.models import Session, User, now

hasher = PasswordHasher()
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(32))


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def password_hash(password):
    require(12 <= len(password) <= 256, "Password must contain 12–256 characters")
    return hasher.hash(password)


def verify(encoded, password):
    try:
        return hasher.verify(encoded, password)
    except (VerificationError, InvalidHashError):
        return False


def login(db, email, password, ttl):
    user = db.scalar(select(User).where(User.email == email.strip().lower()).with_for_update())
    valid = verify(user.password_hash if user else DUMMY_HASH, password)
    if (
        not user
        or not user.active
        or (user.locked_until and user.locked_until > now())
        or not valid
    ):
        if user:
            user.failed_logins += 1
            if user.failed_logins >= 5:
                user.locked_until = now() + timedelta(minutes=15)
            db.commit()  # Persist failed-login protection even though the request fails.
        raise BusinessError("Invalid credentials or temporarily locked account", 401)
    user.failed_logins = 0
    user.locked_until = None
    token, csrf = secrets.token_urlsafe(48), secrets.token_urlsafe(32)
    db.add(
        Session(
            user_id=user.id,
            token_hash=digest(token),
            csrf_hash=digest(csrf),
            expires_at=now() + timedelta(seconds=ttl),
        )
    )
    db.flush()
    return user, token, csrf


def change_password(db, user, old, new):
    require(verify(user.password_hash, old), "Current password is incorrect", 403)
    user.password_hash = password_hash(new)
    db.execute(delete(Session).where(Session.user_id == user.id))
