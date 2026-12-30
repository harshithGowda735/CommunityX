"""Gate 4A temple travel assistance state machine records

Revision ID: 0006_temple_travel
Revises: 0005_gate4_actions
Create Date: 2026-12-30
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0006_temple_travel"
down_revision = "0005_gate4_actions"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "travel_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("mother_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("voice_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("voice_sessions.id"), nullable=True),
        sa.Column("state", sa.String(32), nullable=False, server_default="DESTINATION_REQUIRED"),
        sa.Column("destination_name", sa.String(200), nullable=True),
        sa.Column("destination_address", sa.Text(), nullable=True),
        sa.Column("destination_lat", sa.String(32), nullable=True),
        sa.Column("destination_lng", sa.String(32), nullable=True),
        sa.Column("pickup_label", sa.Text(), nullable=True),
        sa.Column("pickup_lat", sa.String(32), nullable=True),
        sa.Column("pickup_lng", sa.String(32), nullable=True),
        sa.Column("vehicle_category", sa.String(64), nullable=False, server_default="Uber Auto"),
        sa.Column("currency", sa.String(8), nullable=False, server_default="INR"),
        sa.Column("fare_estimate_text", sa.String(64), nullable=True),
        sa.Column("estimate_source", sa.String(48), nullable=False, server_default="unavailable"),
        sa.Column("estimate_retrieved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("estimate_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("uber_deep_link", sa.Text(), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("booking_reference", sa.String(128), nullable=True),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("idempotency_key", sa.String(128), nullable=True, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_travel_requests_mother_id", "travel_requests", ["mother_id"])
    op.create_index("ix_travel_requests_state", "travel_requests", ["state"])
    op.create_index("ix_travel_requests_created_at", "travel_requests", ["created_at"])


def downgrade():
    op.drop_table("travel_requests")
