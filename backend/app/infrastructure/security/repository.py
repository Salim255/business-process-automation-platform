from dataclasses import asdict, fields
from datetime import timedelta

from sqlalchemy import case, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session as DBSession

from app.core.errors import require
from app.infrastructure.database import models as m
from app.modules.authentication.auth_shared.types.records import (
    Account,
    BrowserSession,
    Challenge,
    Grant,
    MfaSecret,
)

GRANTS = {
    "reset": m.PasswordResetToken,
    "verification": m.EmailVerificationToken,
    "invitation": m.Invitation,
}


def convert(cls, row):
    return cls(**{f.name: getattr(row, f.name) for f in fields(cls)}) if row else None


class SqlAuthenticationRepository:
    def __init__(self, db: DBSession):
        self.db = db

    def _one(self, model, predicate, lock=False):
        query = select(model).where(predicate).execution_options(populate_existing=True)
        return self.db.scalar(query.with_for_update(key_share=True) if lock else query)

    def _save(self, model, key, record):
        row = self.db.get(model, key)
        if row is None:
            row = model(**asdict(record))
            self.db.add(row)
        else:
            for name, value in asdict(record).items():
                setattr(row, name, value)
        self.db.flush()

    def account(self, *, email=None, user_id=None, lock=False):
        return convert(
            Account,
            self._one(m.User, m.User.id == user_id if user_id else m.User.email == email, lock),
        )

    def save_account(self, account):
        new = self.db.get(m.User, account.id) is None
        self._save(m.User, account.id, account)
        if new:
            self.db.add(m.UserProfile(user_id=account.id))
            self.db.flush()

    def profile(self, user_id):
        user = self.db.get(m.User, user_id)
        organizations = []
        for member, org in self.db.execute(
            select(m.Member, m.Organization)
            .join(m.Organization)
            .where(m.Member.user_id == user_id)
            .order_by(m.Member.created_at)
        ):
            roles = list(
                self.db.scalars(
                    select(m.MemberRole.role_name).where(m.MemberRole.member_id == member.id)
                )
            )
            organizations.append(
                {"id": org.id, "name": org.name, "member_id": member.id, "roles": roles}
            )
        pref = self.db.get(m.UserPreference, user_id)
        return {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "email_verified": user.email_verified,
            "organizations": organizations,
            "theme": pref.theme if pref else "light",
        }

    def session(self, *, token_hash=None, session_id=None, lock=False):
        return convert(
            BrowserSession,
            self._one(
                m.Session,
                m.Session.id == session_id if session_id else m.Session.token_hash == token_hash,
                lock,
            ),
        )

    def save_session(self, session):
        self._save(m.Session, session.id, session)

    def sessions(self, user_id):
        return [
            convert(BrowserSession, row)
            for row in self.db.scalars(
                select(m.Session)
                .where(m.Session.user_id == user_id)
                .order_by(m.Session.created_at.desc())
            )
        ]

    def revoke_sessions(self, user_id, stamp):
        self.db.execute(
            update(m.Session)
            .where(m.Session.user_id == user_id, m.Session.revoked_at.is_(None))
            .values(revoked_at=stamp)
        )

    def challenge(self, token_hash, lock=False):
        return convert(
            Challenge,
            self._one(
                m.AuthenticationChallenge, m.AuthenticationChallenge.token_hash == token_hash, lock
            ),
        )

    def save_challenge(self, challenge):
        self._save(m.AuthenticationChallenge, challenge.id, challenge)

    def grant(self, kind, token_hash, lock=False):
        model = GRANTS[kind]
        return convert(Grant, self._one(model, model.token_hash == token_hash, lock))

    def save_grant(self, kind, grant):
        self._save(GRANTS[kind], grant.id, grant)

    def invalidate_grants(self, kind, user_id, stamp):
        model = GRANTS[kind]
        self.db.execute(
            update(model)
            .where(model.user_id == user_id, model.consumed_at.is_(None))
            .values(revoked_at=stamp)
        )

    def mfa(self, user_id, lock=False):
        return convert(
            MfaSecret, self._one(m.MfaCredential, m.MfaCredential.user_id == user_id, lock)
        )

    def save_mfa(self, credential):
        self._save(m.MfaCredential, credential.user_id, credential)

    def add_recovery(self, user_id, hashes):
        self.db.add_all([m.RecoveryCode(user_id=user_id, code_hash=h) for h in hashes])
        self.db.flush()

    def consume_recovery(self, user_id, code_hash, stamp):
        return (
            self.db.scalar(
                update(m.RecoveryCode)
                .where(
                    m.RecoveryCode.user_id == user_id,
                    m.RecoveryCode.code_hash == code_hash,
                    m.RecoveryCode.consumed_at.is_(None),
                )
                .values(consumed_at=stamp)
                .returning(m.RecoveryCode.id)
            )
            is not None
        )

    def revoke_recovery(self, user_id, stamp):
        self.db.execute(
            update(m.RecoveryCode)
            .where(m.RecoveryCode.user_id == user_id, m.RecoveryCode.consumed_at.is_(None))
            .values(consumed_at=stamp)
        )

    def recovery_count(self, user_id):
        return self.db.scalar(
            select(func.count())
            .select_from(m.RecoveryCode)
            .where(m.RecoveryCode.user_id == user_id, m.RecoveryCode.consumed_at.is_(None))
        )

    def requires_mfa(self, user_id):
        return bool(
            self.db.scalar(
                select(m.SecurityPolicy.organization_id)
                .join(m.Member, m.Member.organization_id == m.SecurityPolicy.organization_id)
                .join(m.MemberRole, m.MemberRole.member_id == m.Member.id)
                .where(
                    m.Member.user_id == user_id,
                    m.SecurityPolicy.require_privileged_mfa.is_(True),
                    m.MemberRole.role_name.in_(["administrator", "designer", "manager", "finance"]),
                )
                .limit(1)
            )
        )

    def throttle(self, key, stamp, seconds):
        stale = m.SecurityBucket.started_at <= stamp - timedelta(seconds=seconds)
        statement = (
            insert(m.SecurityBucket)
            .values(key=key, started_at=stamp, count=1)
            .on_conflict_do_update(
                index_elements=[m.SecurityBucket.key],
                set_={
                    "count": case((stale, 1), else_=m.SecurityBucket.count + 1),
                    "started_at": case((stale, stamp), else_=m.SecurityBucket.started_at),
                },
            )
            .returning(m.SecurityBucket.count)
        )
        # Throttle state intentionally commits independently of a rejected business transaction.
        with self.db.get_bind().begin() as connection:
            return connection.scalar(statement)

    def attempt(self, user_id, subject_hash, accepted):
        self.db.add(
            m.AuthenticationAttempt(user_id=user_id, subject_hash=subject_hash, accepted=accepted)
        )

    def commit_security_failure(self):
        # Failure counters/audit must survive the HTTP error rollback. Call only before business mutations.
        self.db.commit()

    def add_membership(self, user_id, organization_id, roles):
        require(
            not self.db.scalar(
                select(m.Member.id).where(
                    m.Member.user_id == user_id, m.Member.organization_id == organization_id
                )
            ),
            "Invitation cannot be accepted",
            409,
        )
        member = m.Member(user_id=user_id, organization_id=organization_id)
        self.db.add(member)
        self.db.flush()
        self.db.add_all([m.MemberRole(member_id=member.id, role_name=role) for role in roles])
        self.db.flush()

    def update_profile(self, user_id, name, theme):
        self.db.get(m.User, user_id).name = name
        pref = self.db.get(m.UserPreference, user_id)
        if not pref:
            pref = m.UserPreference(user_id=user_id)
            self.db.add(pref)
        pref.theme = theme
        self.db.flush()
        return self.profile(user_id)

    def cleanup(self, stamp, retention_days):
        deleted = self.db.execute(
            delete(m.Session).where(
                (m.Session.expires_at <= stamp) | m.Session.revoked_at.is_not(None)
            )
        ).rowcount
        self.db.execute(delete(m.SecurityOutbox).where(m.SecurityOutbox.expires_at <= stamp))
        self.db.execute(
            delete(m.SecurityBucket).where(m.SecurityBucket.started_at < stamp - timedelta(days=1))
        )
        self.db.execute(
            delete(m.AuthenticationChallenge).where(m.AuthenticationChallenge.expires_at <= stamp)
        )
        self.db.execute(
            delete(m.AuthenticationAttempt).where(
                m.AuthenticationAttempt.created_at < stamp - timedelta(days=retention_days)
            )
        )
        return deleted

    def invitation_by_id(self, invitation_id, lock=False):
        return convert(Grant, self._one(m.Invitation, m.Invitation.id == invitation_id, lock))

    def invitations(self, organization_id):
        return [
            {
                "id": row.id,
                "email": row.email,
                "roles": row.roles,
                "expires_at": row.expires_at,
                "consumed_at": row.consumed_at,
                "revoked_at": row.revoked_at,
            }
            for row in self.db.scalars(
                select(m.Invitation)
                .where(m.Invitation.organization_id == organization_id)
                .order_by(m.Invitation.created_at.desc())
                .limit(100)
            )
        ]
