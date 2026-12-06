"""notifications: attempts, last attempt, last error (retry and admin view, S2-19)

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-05
"""
from alembic import op
import sqlalchemy as sa

revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('notifications') as batch:
        batch.add_column(sa.Column('attempts', sa.Integer(), nullable=False, server_default='0'))
        batch.add_column(sa.Column('last_attempt_at', sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column('last_error', sa.String(length=40), nullable=True))
    # Rows from before this migration were tried once.
    op.execute("UPDATE notifications SET attempts = 1, last_attempt_at = COALESCE(sent_at, created_at) "
               "WHERE status IN ('sent', 'failed')")
    op.execute("UPDATE notifications SET last_error = 'email_error' WHERE status = 'failed'")


def downgrade() -> None:
    with op.batch_alter_table('notifications') as batch:
        batch.drop_column('last_error')
        batch.drop_column('last_attempt_at')
        batch.drop_column('attempts')
