"""Enforce immutable versions, append-only history, money and activity references."""

from alembic import op

revision = "20261211_invariants"
down_revision = "5de770666137"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE FUNCTION bpa_immutable_published() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF OLD.status = 'published' THEN
        RAISE EXCEPTION 'Published versions are immutable' USING ERRCODE = '23514';
      END IF;
      IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
      RETURN NEW;
    END $$;
    CREATE FUNCTION bpa_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      RAISE EXCEPTION 'History is append-only' USING ERRCODE = '23514';
    END $$;
    """)
    for table in ("form_versions", "workflow_versions"):
        op.execute(
            f"CREATE TRIGGER immutable_published BEFORE UPDATE OR DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION bpa_immutable_published()"
        )
    for table in (
        "execution_events",
        "audit_events",
        "request_status_history",
        "approval_decisions",
        "form_submissions",
        "task_assignments",
    ):
        op.execute(
            f"CREATE TRIGGER append_only BEFORE UPDATE OR DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION bpa_append_only()"
        )
    op.execute(
        "ALTER TABLE purchase_request_details ADD CONSTRAINT positive_amount CHECK (amount > 0)"
    )
    op.execute(
        "ALTER TABLE business_requests ADD CONSTRAINT valid_request_status CHECK (status IN ('draft','submitted','under_review','approved','rejected','cancelled'))"
    )
    op.execute(
        "ALTER TABLE approval_decisions ADD CONSTRAINT valid_decision CHECK (outcome IN ('approved','rejected') AND (outcome != 'rejected' OR length(trim(reason)) > 0))"
    )
    # Task activity is resolved through its exact instance version, enforced by a trigger.
    op.execute("""
    CREATE FUNCTION bpa_task_activity() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF NOT EXISTS (SELECT 1 FROM workflow_instances i JOIN activity_definitions a ON
        a.workflow_version_id = i.workflow_version_id WHERE i.id = NEW.instance_id AND a.key = NEW.activity_key) THEN
        RAISE EXCEPTION 'Task activity must belong to instance workflow version' USING ERRCODE = '23503';
      END IF;
      RETURN NEW;
    END $$;
    CREATE TRIGGER task_activity BEFORE INSERT OR UPDATE ON task_instances FOR EACH ROW EXECUTE FUNCTION bpa_task_activity();
    """)


def downgrade():
    op.execute("DROP TRIGGER task_activity ON task_instances")
    op.execute("DROP FUNCTION bpa_task_activity()")
    op.drop_constraint("positive_amount", "purchase_request_details")
    op.drop_constraint("valid_request_status", "business_requests")
    op.drop_constraint("valid_decision", "approval_decisions")
    for table in ("form_versions", "workflow_versions"):
        op.execute(f"DROP TRIGGER immutable_published ON {table}")
    for table in (
        "execution_events",
        "audit_events",
        "request_status_history",
        "approval_decisions",
        "form_submissions",
        "task_assignments",
    ):
        op.execute(f"DROP TRIGGER append_only ON {table}")
    op.execute("DROP FUNCTION bpa_immutable_published()")
    op.execute("DROP FUNCTION bpa_append_only()")
