import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Entity:
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Organization(Entity, Base):
    __tablename__ = "organizations"
    name: Mapped[str] = mapped_column(String(160))


class User(Entity, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(254), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    password_hash: Mapped[str] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class UserProfile(Base):
    __tablename__ = "user_profiles"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    job_title: Mapped[str] = mapped_column(String(160), default="")


class Member(Entity, Base):
    __tablename__ = "organization_members"
    __table_args__ = (UniqueConstraint("organization_id", "user_id"),)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)


class Role(Base):
    __tablename__ = "roles"
    name: Mapped[str] = mapped_column(String(40), primary_key=True)
    label: Mapped[str] = mapped_column(String(100))


class Permission(Base):
    __tablename__ = "permissions"
    name: Mapped[str] = mapped_column(String(60), primary_key=True)


class RolePermission(Base):
    __tablename__ = "role_permissions"
    role_name: Mapped[str] = mapped_column(ForeignKey("roles.name"), primary_key=True)
    permission_name: Mapped[str] = mapped_column(ForeignKey("permissions.name"), primary_key=True)


class MemberRole(Base):
    __tablename__ = "member_roles"
    member_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organization_members.id"), primary_key=True
    )
    role_name: Mapped[str] = mapped_column(ForeignKey("roles.name"), primary_key=True)


class Session(Entity, Base):
    __tablename__ = "sessions"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    csrf_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now, server_default=text("CURRENT_TIMESTAMP")
    )
    authenticated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now, server_default=text("CURRENT_TIMESTAMP")
    )
    rotated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now, server_default=text("CURRENT_TIMESTAMP")
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    remember: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    mfa_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    device_label: Mapped[str] = mapped_column(
        String(160), default="Unknown browser", server_default="Unknown browser"
    )


class UserPreference(Base):
    __tablename__ = "user_preferences"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    theme: Mapped[str] = mapped_column(String(10), default="light")


class Department(Entity, Base):
    __tablename__ = "departments"
    __table_args__ = (UniqueConstraint("organization_id", "name"),)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    parent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("departments.id"))
    manager_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organization_members.id"))
    version: Mapped[int] = mapped_column(Integer, default=1)


class DepartmentMembership(Base):
    __tablename__ = "department_memberships"
    department_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("departments.id"), primary_key=True)
    member_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organization_members.id"), primary_key=True
    )


class Team(Entity, Base):
    __tablename__ = "teams"
    __table_args__ = (UniqueConstraint("organization_id", "name"),)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))


class TeamMembership(Base):
    __tablename__ = "team_memberships"
    team_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("teams.id"), primary_key=True)
    member_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organization_members.id"), primary_key=True
    )


class ReportingRelationship(Base):
    __tablename__ = "reporting_relationships"
    employee_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organization_members.id"), primary_key=True
    )
    manager_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organization_members.id"))


class FormDefinition(Entity, Base):
    __tablename__ = "form_definitions"
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    archived: Mapped[bool] = mapped_column(Boolean, default=False)


class FormVersion(Entity, Base):
    __tablename__ = "form_versions"
    __table_args__ = (UniqueConstraint("definition_id", "number"),)
    definition_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("form_definitions.id"), index=True)
    number: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="draft")
    schema: Mapped[dict] = mapped_column(JSONB)
    version: Mapped[int] = mapped_column(Integer, default=1)


class FormSubmission(Entity, Base):
    __tablename__ = "form_submissions"
    form_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("form_versions.id"))
    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organization_members.id"))
    values: Mapped[dict] = mapped_column(JSONB)


class WorkflowDefinition(Entity, Base):
    __tablename__ = "workflow_definitions"
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    archived: Mapped[bool] = mapped_column(Boolean, default=False)


class WorkflowVersion(Entity, Base):
    __tablename__ = "workflow_versions"
    __table_args__ = (UniqueConstraint("definition_id", "number"),)
    definition_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workflow_definitions.id"), index=True
    )
    number: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="draft")
    form_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("form_versions.id"))
    structure: Mapped[dict] = mapped_column(JSONB)
    executable: Mapped[bool] = mapped_column(Boolean, default=False)
    version: Mapped[int] = mapped_column(Integer, default=1)


class ActivityDefinition(Base):
    __tablename__ = "activity_definitions"
    workflow_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workflow_versions.id"), primary_key=True
    )
    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    kind: Mapped[str] = mapped_column(String(20))
    label: Mapped[str] = mapped_column(String(160))
    position: Mapped[int] = mapped_column(Integer)


class TransitionDefinition(Entity, Base):
    __tablename__ = "transition_definitions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["workflow_version_id", "source"],
            ["activity_definitions.workflow_version_id", "activity_definitions.key"],
            name="transition_source_activity",
        ),
        ForeignKeyConstraint(
            ["workflow_version_id", "target"],
            ["activity_definitions.workflow_version_id", "activity_definitions.key"],
            name="transition_target_activity",
        ),
        UniqueConstraint("workflow_version_id", "source", "target", name="unique_transition"),
    )
    workflow_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workflow_versions.id"), index=True
    )
    source: Mapped[str] = mapped_column(String(80))
    target: Mapped[str] = mapped_column(String(80))


class BusinessRequest(Entity, Base):
    __tablename__ = "business_requests"
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    requester_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organization_members.id"), index=True
    )
    department_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("departments.id"))
    workflow_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workflow_versions.id"))
    form_submission_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("form_submissions.id"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(Integer, default=1)


class PurchaseRequestDetail(Base):
    __tablename__ = "purchase_request_details"
    request_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("business_requests.id"), primary_key=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(16, 2))
    currency: Mapped[str] = mapped_column(String(3))
    justification: Mapped[str] = mapped_column(Text)
    form_values: Mapped[dict] = mapped_column(JSONB)


class WorkflowInstance(Entity, Base):
    __tablename__ = "workflow_instances"
    request_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("business_requests.id"), unique=True)
    workflow_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workflow_versions.id"))
    status: Mapped[str] = mapped_column(String(20), default="running")
    outcome: Mapped[str | None] = mapped_column(String(20))


class TaskInstance(Entity, Base):
    __tablename__ = "task_instances"
    instance_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workflow_instances.id"), index=True)
    activity_key: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(Integer, default=1)


class TaskAssignment(Base):
    __tablename__ = "task_assignments"
    task_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("task_instances.id"), primary_key=True)
    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organization_members.id"), index=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ApprovalDecision(Entity, Base):
    __tablename__ = "approval_decisions"
    task_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("task_instances.id"), unique=True)
    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organization_members.id"))
    outcome: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(Text)


class ExecutionEvent(Entity, Base):
    __tablename__ = "execution_events"
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    instance_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workflow_instances.id"), index=True)
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organization_members.id"))
    event_type: Mapped[str] = mapped_column(String(80))
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    correlation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    details: Mapped[dict] = mapped_column(JSONB, default=dict)


class RequestStatusHistory(Entity, Base):
    __tablename__ = "request_status_history"
    request_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("business_requests.id"), index=True)
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organization_members.id"))
    status: Mapped[str] = mapped_column(String(20))


class AuditEvent(Entity, Base):
    __tablename__ = "audit_events"
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    event_type: Mapped[str] = mapped_column(String(80))
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    correlation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), default=uuid.uuid4)
    details: Mapped[dict] = mapped_column(JSONB, default=dict)


class Notification(Entity, Base):
    __tablename__ = "notifications"
    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organization_members.id"), index=True)
    request_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("business_requests.id"))
    message: Mapped[str] = mapped_column(String(300))
    read: Mapped[bool] = mapped_column(Boolean, default=False)


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"
    member_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organization_members.id"), primary_key=True
    )
    in_app_enabled: Mapped[bool] = mapped_column(Boolean, default=True)


class AuthenticationChallenge(Entity, Base):
    __tablename__ = "authentication_challenges"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    csrf_hash: Mapped[str] = mapped_column(String(64))
    purpose: Mapped[str] = mapped_column(String(20))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    remember: Mapped[bool] = mapped_column(Boolean, default=False)


class GrantColumns:
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organizations.id"), index=True
    )
    issuer_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    email: Mapped[str] = mapped_column(String(254))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    roles: Mapped[list] = mapped_column(JSONB, default=list)


class PasswordResetToken(GrantColumns, Entity, Base):
    __tablename__ = "password_reset_tokens"


class EmailVerificationToken(GrantColumns, Entity, Base):
    __tablename__ = "email_verification_tokens"


class Invitation(GrantColumns, Entity, Base):
    __tablename__ = "invitations"


class MfaCredential(Base):
    __tablename__ = "mfa_credentials"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    encrypted_secret: Mapped[str] = mapped_column(Text)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    last_timecode: Mapped[int] = mapped_column(Integer, default=-1)
    enrollment_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RecoveryCode(Entity, Base):
    __tablename__ = "recovery_codes"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    code_hash: Mapped[str] = mapped_column(String(64), unique=True)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SecurityPolicy(Base):
    __tablename__ = "security_policies"
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), primary_key=True
    )
    require_privileged_mfa: Mapped[bool] = mapped_column(Boolean, default=False)


class AuthenticationAttempt(Entity, Base):
    __tablename__ = "authentication_attempts"
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    subject_hash: Mapped[str] = mapped_column(String(64), index=True)
    accepted: Mapped[bool] = mapped_column(Boolean)


class SecurityBucket(Base):
    __tablename__ = "security_buckets"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    count: Mapped[int] = mapped_column(Integer)


class AuthenticationEvent(Entity, Base):
    __tablename__ = "authentication_events"
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organizations.id"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(80), index=True)
    correlation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), default=uuid.uuid4)
    details: Mapped[dict] = mapped_column(JSONB, default=dict)


class SecurityOutbox(Entity, Base):
    __tablename__ = "security_outbox"
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    issuer_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organizations.id"), index=True
    )
    kind: Mapped[str] = mapped_column(String(30))
    encrypted_payload: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
