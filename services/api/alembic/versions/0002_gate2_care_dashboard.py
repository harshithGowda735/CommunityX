"""Gate 2 family dashboard, reminders, auth, consent, activity, safety

Revision ID: 0002_gate2
Revises: 0001_gate0
Create Date: 2026-12-28
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0002_gate2"
down_revision = "0001_gate0"
branch_labels = None
depends_on = None


def upgrade():
    # Extend users
    op.add_column("users", sa.Column("email", sa.String(255), nullable=True))
    op.add_column("users", sa.Column("password_hash", sa.String(255), nullable=True))
    op.add_column("users", sa.Column("timezone", sa.String(64), nullable=False, server_default="Asia/Kolkata"))
    op.add_column("users", sa.Column("last_active_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # Extend family_relationships
    op.add_column("family_relationships", sa.Column("status", sa.String(24), nullable=False, server_default="pending"))
    op.add_column("family_relationships", sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("family_relationships", sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.create_unique_constraint("uq_family_relationship_pair", "family_relationships", ["mother_id", "family_id"])
    op.create_index("ix_family_relationship_mother", "family_relationships", ["mother_id"])
    op.create_index("ix_family_relationship_family", "family_relationships", ["family_id"])

    # Extend devices, voice_sessions, consent_preferences, audit_events
    op.add_column("devices", sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("voice_sessions", sa.Column("language", sa.String(32), nullable=False, server_default="en-IN"))
    op.add_column("voice_sessions", sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_voice_sessions_mother", "voice_sessions", ["mother_id"])
    op.add_column("consent_preferences", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.create_unique_constraint("uq_consent_user_key", "consent_preferences", ["user_id", "key"])
    op.add_column("audit_events", sa.Column("details_json", sa.Text(), nullable=True))

    # auth_sessions
    op.create_table(
        "auth_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])
    op.create_index("ix_auth_sessions_token_hash", "auth_sessions", ["token_hash"], unique=True)

    # conversation_turns
    op.create_table(
        "conversation_turns",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("voice_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("voice_sessions.id"), nullable=False),
        sa.Column("mother_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("speaker", sa.String(16), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("language", sa.String(32), nullable=False),
        sa.Column("actions_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_conversation_turns_voice_session_id", "conversation_turns", ["voice_session_id"])
    op.create_index("ix_conversation_turns_mother_id", "conversation_turns", ["mother_id"])
    op.create_index("ix_conversation_turns_created_at", "conversation_turns", ["created_at"])

    # reminders
    op.create_table(
        "reminders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("mother_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(32), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("timezone", sa.String(64), nullable=False),
        sa.Column("recurrence_rule", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("next_delivery_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivery_attempts", sa.Integer(), nullable=False),
        sa.Column("last_delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_reminders_mother_id", "reminders", ["mother_id"])
    op.create_index("ix_reminders_scheduled_at", "reminders", ["scheduled_at"])
    op.create_index("ix_reminders_status", "reminders", ["status"])

    # reminder_events
    op.create_table(
        "reminder_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("reminder_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("reminders.id"), nullable=False),
        sa.Column("mother_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("voice_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("voice_sessions.id"), nullable=True),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_type", sa.String(48), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("idempotency_key", sa.String(128), nullable=True, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_reminder_events_reminder_id", "reminder_events", ["reminder_id"])
    op.create_index("ix_reminder_events_mother_id", "reminder_events", ["mother_id"])
    op.create_index("ix_reminder_events_event_type", "reminder_events", ["event_type"])
    op.create_index("ix_reminder_events_created_at", "reminder_events", ["created_at"])

    # activity_events
    op.create_table(
        "activity_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("mother_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("voice_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("voice_sessions.id"), nullable=True),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("summary", sa.String(300), nullable=False),
        sa.Column("details_json", sa.Text(), nullable=True),
        sa.Column("consent_key", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_activity_events_mother_id", "activity_events", ["mother_id"])
    op.create_index("ix_activity_events_event_type", "activity_events", ["event_type"])
    op.create_index("ix_activity_events_created_at", "activity_events", ["created_at"])

    # safety_alerts
    op.create_table(
        "safety_alerts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("mother_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("voice_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("voice_sessions.id"), nullable=True),
        sa.Column("alert_type", sa.String(48), nullable=False),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("detected_summary", sa.Text(), nullable=False),
        sa.Column("action_taken", sa.Text(), nullable=False),
        sa.Column("follow_up_needed", sa.Boolean(), nullable=False),
        sa.Column("is_simulation", sa.Boolean(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_safety_alerts_mother_id", "safety_alerts", ["mother_id"])
    op.create_index("ix_safety_alerts_created_at", "safety_alerts", ["created_at"])


def downgrade():
    op.drop_table("safety_alerts")
    op.drop_table("activity_events")
    op.drop_table("reminder_events")
    op.drop_table("reminders")
    op.drop_table("conversation_turns")
    op.drop_table("auth_sessions")

    op.drop_column("audit_events", "details_json")
    op.drop_constraint("uq_consent_user_key", "consent_preferences", type_="unique")
    op.drop_column("consent_preferences", "updated_at")
    op.drop_index("ix_voice_sessions_mother", table_name="voice_sessions")
    op.drop_column("voice_sessions", "ended_at")
    op.drop_column("voice_sessions", "language")
    op.drop_column("devices", "last_seen_at")

    op.drop_index("ix_family_relationship_family", table_name="family_relationships")
    op.drop_index("ix_family_relationship_mother", table_name="family_relationships")
    op.drop_constraint("uq_family_relationship_pair", "family_relationships", type_="unique")
    op.drop_column("family_relationships", "created_at")
    op.drop_column("family_relationships", "accepted_at")
    op.drop_column("family_relationships", "status")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_column("users", "last_active_at")
    op.drop_column("users", "timezone")
    op.drop_column("users", "password_hash")
    op.drop_column("users", "email")
