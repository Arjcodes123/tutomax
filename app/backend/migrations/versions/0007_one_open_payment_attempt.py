"""one open payment attempt per invoice and payer

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-03
"""
from alembic import op
import sqlalchemy as sa

revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Doubles left by two requests at the same moment would stop the index: the newest stays open, the rest close.
    op.execute(
        "UPDATE payments SET status = 'failed', failure_code = 'expired', "
        "failure_message = 'This payment was not finished in time. Please try again.', completed_at = CURRENT_TIMESTAMP "
        "WHERE status = 'pending' AND id NOT IN (SELECT MAX(id) FROM payments WHERE status = 'pending' "
        "GROUP BY invoice_id, payer_user_id, gateway)")
    op.create_index('uq_payment_open_attempt', 'payments', ['invoice_id', 'payer_user_id', 'gateway'], unique=True,
                    sqlite_where=sa.text("status = 'pending'"), postgresql_where=sa.text("status = 'pending'"))


def downgrade() -> None:
    op.drop_index('uq_payment_open_attempt', table_name='payments')
