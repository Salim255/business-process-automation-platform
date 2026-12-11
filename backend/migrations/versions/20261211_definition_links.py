"""Constrain exact activity references and freeze published activity projections."""

from alembic import op

revision = "20261211_definition_links"
down_revision = "20261211_invariants"
branch_labels = None
depends_on = None


def upgrade():
    op.create_foreign_key(
        "transition_source_activity",
        "transition_definitions",
        "activity_definitions",
        ["workflow_version_id", "source"],
        ["workflow_version_id", "key"],
    )
    op.create_foreign_key(
        "transition_target_activity",
        "transition_definitions",
        "activity_definitions",
        ["workflow_version_id", "target"],
        ["workflow_version_id", "key"],
    )
    op.create_unique_constraint(
        "unique_transition", "transition_definitions", ["workflow_version_id", "source", "target"]
    )
    op.execute("""
    CREATE FUNCTION bpa_immutable_activity() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE version_id uuid;
    BEGIN
      IF TG_OP = 'INSERT' THEN version_id := NEW.workflow_version_id;
      ELSE version_id := OLD.workflow_version_id; END IF;
      IF EXISTS (SELECT 1 FROM workflow_versions WHERE id = version_id AND status = 'published') THEN
        RAISE EXCEPTION 'Published activities and transitions are immutable' USING ERRCODE = '23514';
      END IF;
      IF TG_OP = 'UPDATE' AND NEW.workflow_version_id != OLD.workflow_version_id THEN
        RAISE EXCEPTION 'Cannot move activity between versions' USING ERRCODE = '23514';
      END IF;
      IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
      RETURN NEW;
    END $$;
    """)
    for table in ("activity_definitions", "transition_definitions"):
        op.execute(
            f"CREATE TRIGGER immutable_activity BEFORE INSERT OR UPDATE OR DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION bpa_immutable_activity()"
        )


def downgrade():
    for table in ("activity_definitions", "transition_definitions"):
        op.execute(f"DROP TRIGGER immutable_activity ON {table}")
    op.execute("DROP FUNCTION bpa_immutable_activity()")
    op.drop_constraint("unique_transition", "transition_definitions")
    op.drop_constraint("transition_target_activity", "transition_definitions")
    op.drop_constraint("transition_source_activity", "transition_definitions")
