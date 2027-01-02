"""Enable conversation_transcript_sharing default for family dashboard visibility

Revision ID: 0010_transcript_sharing_default
Revises: 0009_medication_reminder_fields
Create Date: 2027-01-02
"""

from alembic import op


revision = "0010_transcript_sharing_default"
down_revision = "0009_medication_reminder_fields"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        UPDATE consent_preferences
        SET enabled = true
        WHERE key = 'conversation_transcript_sharing' AND enabled = false
        """
    )


def downgrade():
    pass
