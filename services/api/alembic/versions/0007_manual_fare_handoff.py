"""Gate 4A amendment: manual Uber fare handoff provenance fields

Revision ID: 0007_manual_fare_handoff
Revises: 0006_temple_travel
Create Date: 2026-12-30
"""

from alembic import op
import sqlalchemy as sa


revision = "0007_manual_fare_handoff"
down_revision = "0006_temple_travel"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("travel_requests", sa.Column("reported_fare_amount", sa.Integer(), nullable=True))
    op.add_column("travel_requests", sa.Column("fare_reported_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "travel_requests",
        sa.Column("provider", sa.String(32), nullable=False, server_default="uber"),
    )
    op.add_column(
        "travel_requests",
        sa.Column("handoff_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column("travel_requests", sa.Column("user_reported_outcome", sa.String(48), nullable=True))
    op.add_column("travel_requests", sa.Column("outcome_reported_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "travel_requests",
        sa.Column("booking_verified_by_provider", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )


def downgrade():
    op.drop_column("travel_requests", "booking_verified_by_provider")
    op.drop_column("travel_requests", "outcome_reported_at")
    op.drop_column("travel_requests", "user_reported_outcome")
    op.drop_column("travel_requests", "handoff_count")
    op.drop_column("travel_requests", "provider")
    op.drop_column("travel_requests", "fare_reported_at")
    op.drop_column("travel_requests", "reported_fare_amount")
