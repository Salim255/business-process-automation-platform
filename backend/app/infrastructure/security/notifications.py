import json
from datetime import timedelta
from uuid import UUID

from app.infrastructure.database.models import SecurityOutbox
from app.modules.authentication.auth_shared.contracts.primitives import IClock, IEncryptionService


class LocalOutboxSender:
    def __init__(self, db, encryption: IEncryptionService, clock: IClock):
        self.db, self.encryption, self.clock = db, encryption, clock
        encryption.encrypt(
            ""
        )  # Fail equally for known and unknown recipients when keys are unavailable.

    def send(
        self,
        kind: str,
        email: str,
        token: str,
        user_id: UUID | None,
        organization_id: UUID | None = None,
        issuer_id: UUID | None = None,
    ) -> None:
        # The transport envelope is encrypted; grant tables contain token hashes only.
        encrypted = self.encryption.encrypt(
            json.dumps({"recipient": email, "token": token, "kind": kind})
        )
        self.db.add(
            SecurityOutbox(
                user_id=user_id,
                issuer_id=issuer_id,
                organization_id=organization_id,
                kind=kind,
                encrypted_payload=encrypted,
                expires_at=self.clock.now() + timedelta(hours=24),
            )
        )
        self.db.flush()


class LocalSmtpSender:
    """Optional operator-invoked loopback SMTP transport; never connects to an external host."""

    def __init__(self, host="127.0.0.1", port=1025):
        from app.core.errors import require

        require(host in {"127.0.0.1", "::1", "localhost"}, "Only loopback SMTP is supported")
        self.host, self.port = host, port

    def send(self, kind, email, token, user_id=None, organization_id=None, issuer_id=None):
        import smtplib
        from email.message import EmailMessage

        message = EmailMessage()
        message["From"] = "flowline@localhost"
        message["To"] = email
        message["Subject"] = "Flowline " + kind
        message.set_content(
            "Use this single-use token in your local Flowline account page:\n" + token
        )
        with smtplib.SMTP(self.host, self.port, timeout=5) as smtp:
            smtp.send_message(message)
