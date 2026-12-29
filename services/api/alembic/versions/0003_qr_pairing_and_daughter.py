"""Add QR pairing_codes table for passwordless mother onboarding

Revision ID: 0003_qr_pairing
Revises: 0002_gate2
Create Date: 2026-12-29
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0003_qr_pairing"
down_revision = "0002_gate2"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "pairing_codes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("family_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("code_hash", sa.String(64), nullable=False),
        sa.Column("mother_display_name", sa.String(100), nullable=False, server_default="Amma"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_pairing_codes_family_id", "pairing_codes", ["family_id"])
    op.create_index("ix_pairing_codes_code_hash", "pairing_codes", ["code_hash"], unique=True)


def downgrade():
    op.drop_table("pairing_codes")
