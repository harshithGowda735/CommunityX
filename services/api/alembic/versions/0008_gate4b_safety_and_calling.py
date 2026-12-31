"""Gate 4B additive schema: scam incident context, reminder escalation policy & calling foundation

Revision ID: 0008_gate4b_safety_and_calling
Revises: 0007_manual_fare_handoff
Create Date: 2026-12-31
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0008_gate4b_safety_and_calling"
down_revision = "0007_manual_fare_handoff"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("safety_alerts", sa.Column("source_app", sa.String(80), nullable=True))
    op.add_column(
        "safety_alerts",
        sa.Column("evidence_provenance", sa.String(48), nullable=False, server_default="notification_text"),
    )
    op.add_column("safety_alerts", sa.Column("risk_category", sa.String(64), nullable=True))
    op.add_column("safety_alerts", sa.Column("indicators_json", sa.Text(), nullable=True))
    op.add_column("safety_alerts", sa.Column("recommended_action", sa.Text(), nullable=True))
    op.add_column(
        "safety_alerts",
        sa.Column("detection_confidence", sa.String(24), nullable=False, server_default="medium"),
    )
    op.add_column("safety_alerts", sa.Column("follow_up_questions_json", sa.Text(), nullable=True))
    op.add_column("safety_alerts", sa.Column("follow_up_answers_json", sa.Text(), nullable=True))
    op.add_column(
        "safety_alerts",
        sa.Column("incident_status", sa.String(32), nullable=False, server_default="open"),
    )
    op.add_column("safety_alerts", sa.Column("warning_acknowledged_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("safety_alerts", sa.Column("redacted_snippet", sa.Text(), nullable=True))
    op.create_index("ix_safety_alerts_incident_status", "safety_alerts", ["incident_status"])

    op.create_table(
        "reminder_escalation_policies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("mother_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, unique=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("escalation_delay_minutes", sa.Integer(), nullable=False, server_default="15"),
        sa.Column("quiet_hours_start", sa.String(5), nullable=False, server_default="21:30"),
        sa.Column("quiet_hours_end", sa.String(5), nullable=False, server_default="07:30"),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("calling_consent", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("opted_out", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("updated_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_reminder_escalation_policies_mother_id", "reminder_escalation_policies", ["mother_id"])

    op.create_table(
        "reminder_call_attempts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("reminder_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("reminders.id"), nullable=False),
        sa.Column("mother_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("provider", sa.String(48), nullable=False, server_default="simulated"),
        sa.Column("provider_call_id", sa.String(128), nullable=True),
        sa.Column("is_simulation", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("status", sa.String(32), nullable=False, server_default="scheduled"),
        sa.Column("attempt_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("idempotency_key", sa.String(128), nullable=True, unique=True),
        sa.Column("block_reason", sa.Text(), nullable=True),
        sa.Column("mother_response", sa.String(48), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_reminder_call_attempts_reminder_id", "reminder_call_attempts", ["reminder_id"])
    op.create_index("ix_reminder_call_attempts_mother_id", "reminder_call_attempts", ["mother_id"])
    op.create_index("ix_reminder_call_attempts_status", "reminder_call_attempts", ["status"])
    op.create_index("ix_reminder_call_attempts_created_at", "reminder_call_attempts", ["created_at"])


def downgrade():
    op.drop_table("reminder_call_attempts")
    op.drop_table("reminder_escalation_policies")
    op.drop_index("ix_safety_alerts_incident_status", table_name="safety_alerts")
    op.drop_column("safety_alerts", "redacted_snippet")
    op.drop_column("safety_alerts", "warning_acknowledged_at")
    op.drop_column("safety_alerts", "incident_status")
    op.drop_column("safety_alerts", "follow_up_answers_json")
    op.drop_column("safety_alerts", "follow_up_questions_json")
    op.drop_column("safety_alerts", "detection_confidence")
    op.drop_column("safety_alerts", "recommended_action")
    op.drop_column("safety_alerts", "indicators_json")
    op.drop_column("safety_alerts", "risk_category")
    op.drop_column("safety_alerts", "evidence_provenance")
    op.drop_column("safety_alerts", "source_app")
