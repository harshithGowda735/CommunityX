"""Add optional caregiver-confirmed medication fields and taken timestamp to reminders

Revision ID: 0009_medication_reminder_fields
Revises: 0008_gate4b_safety_and_calling
Create Date: 2027-01-02
"""

from alembic import op
import sqlalchemy as sa


revision = "0009_medication_reminder_fields"
down_revision = "0008_gate4b_safety_and_calling"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("reminders", sa.Column("medicine_name", sa.String(160), nullable=True))
    op.add_column("reminders", sa.Column("prescribed_dosage", sa.String(120), nullable=True))
    op.add_column("reminders", sa.Column("tablet_quantity", sa.String(80), nullable=True))
    op.add_column("reminders", sa.Column("meal_timing", sa.String(32), nullable=True))
    op.add_column(
        "reminders",
        sa.Column("prescription_confirmed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.add_column("reminders", sa.Column("prescription_instructions", sa.Text(), nullable=True))
    op.add_column(
        "reminders",
        sa.Column("medicine_taken_confirmed_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade():
    op.drop_column("reminders", "medicine_taken_confirmed_at")
    op.drop_column("reminders", "prescription_instructions")
    op.drop_column("reminders", "prescription_confirmed")
    op.drop_column("reminders", "meal_timing")
    op.drop_column("reminders", "tablet_quantity")
    op.drop_column("reminders", "prescribed_dosage")
    op.drop_column("reminders", "medicine_name")
