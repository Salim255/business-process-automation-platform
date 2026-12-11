import json

from sqlalchemy import or_, select

from app.core.errors import require
from app.infrastructure.database.models import (
    AuthenticationEvent,
    MfaCredential,
    SecurityOutbox,
    SecurityPolicy,
)


class SecurityAdministration:
    def __init__(self, db, encryption, clock, preview_enabled, audit):
        self.db, self.encryption, self.clock, self.preview_enabled, self.audit = (
            db,
            encryption,
            clock,
            preview_enabled,
            audit,
        )

    def policy(self, organization_id):
        policy = self.db.get(SecurityPolicy, organization_id)
        return {"require_privileged_mfa": bool(policy and policy.require_privileged_mfa)}

    def set_policy(self, organization_id, user_id, enabled):
        credential = self.db.get(MfaCredential, user_id)
        require(
            not enabled or credential and credential.enabled,
            "Enroll MFA before requiring it for privileged roles",
        )
        row = self.db.get(SecurityPolicy, organization_id)
        if not row:
            row = SecurityPolicy(organization_id=organization_id)
            self.db.add(row)
        row.require_privileged_mfa = enabled
        self.audit.record("security.policy_changed", user_id, organization_id)
        return self.policy(organization_id)

    def outbox(self, user_id, organization_id):
        require(self.preview_enabled, "Development email preview is disabled", 404)
        rows = self.db.scalars(
            select(SecurityOutbox)
            .where(
                SecurityOutbox.expires_at > self.clock.now(),
                or_(
                    SecurityOutbox.user_id == user_id,
                    (SecurityOutbox.issuer_id == user_id)
                    & (SecurityOutbox.organization_id == organization_id),
                ),
            )
            .order_by(SecurityOutbox.created_at.desc())
            .limit(30)
        )
        return [
            {
                "id": row.id,
                "created_at": row.created_at,
                **json.loads(self.encryption.decrypt(row.encrypted_payload)),
            }
            for row in rows
        ]

    def events(self, user_id, organization_id=None, page=1):
        predicate = (
            AuthenticationEvent.organization_id == organization_id
            if organization_id
            else AuthenticationEvent.user_id == user_id
        )
        rows = self.db.scalars(
            select(AuthenticationEvent)
            .where(predicate)
            .order_by(AuthenticationEvent.created_at.desc())
            .offset((page - 1) * 30)
            .limit(30)
        )
        return [
            {
                "id": row.id,
                "event_type": row.event_type,
                "user_id": row.user_id,
                "organization_id": row.organization_id,
                "created_at": row.created_at,
                "correlation_id": row.correlation_id,
                "details": row.details,
            }
            for row in rows
        ]
