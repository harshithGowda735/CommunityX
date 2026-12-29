"""Gate 3 long-term mother-owned memory and confirmation history

Revision ID: 0004_gate3_memory
Revises: 0003_qr_pairing
Create Date: 2026-12-29
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0004_gate3_memory"
down_revision = "0003_qr_pairing"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "memories",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("mother_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("category", sa.String(40), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("normalized_key", sa.String(180), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="pending"),
        sa.Column("confidence", sa.String(32), nullable=False, server_default="needs_confirmation"),
        sa.Column("shared_with_family", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("source_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("voice_sessions.id"), nullable=True),
        sa.Column("source_note", sa.Text(), nullable=True),
        sa.Column("supersedes_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("memories.id"), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("last_confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_memories_mother_id", "memories", ["mother_id"])
    op.create_index("ix_memories_category", "memories", ["category"])
    op.create_index("ix_memories_normalized_key", "memories", ["normalized_key"])
    op.create_index("ix_memories_status", "memories", ["status"])

    op.create_table(
        "memory_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("memory_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("memories.id"), nullable=False),
        sa.Column("mother_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_type", sa.String(48), nullable=False),
        sa.Column("previous_content", sa.Text(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_memory_events_memory_id", "memory_events", ["memory_id"])
    op.create_index("ix_memory_events_mother_id", "memory_events", ["mother_id"])
    op.create_index("ix_memory_events_event_type", "memory_events", ["event_type"])
    op.create_index("ix_memory_events_created_at", "memory_events", ["created_at"])


def downgrade():
    op.drop_table("memory_events")
    op.drop_table("memories")
