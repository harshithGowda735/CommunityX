"""Gate 4 typed action execution history (music playback & everyday assistance)

Revision ID: 0005_gate4_actions
Revises: 0004_gate3_memory
Create Date: 2026-12-29
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0005_gate4_actions"
down_revision = "0004_gate3_memory"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "action_executions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("mother_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("requested_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("voice_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("voice_sessions.id"), nullable=True),
        sa.Column("action_type", sa.String(48), nullable=False),
        sa.Column("arguments_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("authorization_result", sa.String(32), nullable=False, server_default="authorized"),
        sa.Column("confirmation_required", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="proposed"),
        sa.Column("result_detail", sa.Text(), nullable=True),
        sa.Column("idempotency_key", sa.String(128), nullable=True, unique=True),
        sa.Column("audit_event_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("audit_events.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_action_executions_mother_id", "action_executions", ["mother_id"])
    op.create_index("ix_action_executions_action_type", "action_executions", ["action_type"])
    op.create_index("ix_action_executions_status", "action_executions", ["status"])
    op.create_index("ix_action_executions_created_at", "action_executions", ["created_at"])


def downgrade():
    op.drop_table("action_executions")
