"""rate_hits: per-IP and sign-up notice limits kept in the database (S2-23)

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-05
"""
from alembic import op
import sqlalchemy as sa

revision = '0010'
down_revision = '0009'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('rate_hits',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('bucket', sa.String(length=30), nullable=False),
    sa.Column('subject', sa.String(length=254), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('rate_hits', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_rate_hits_created_at'), ['created_at'], unique=False)
        batch_op.create_index('ix_rate_hits_bucket_subject_created', ['bucket', 'subject', 'created_at'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('rate_hits', schema=None) as batch_op:
        batch_op.drop_index('ix_rate_hits_bucket_subject_created')
        batch_op.drop_index(batch_op.f('ix_rate_hits_created_at'))
    op.drop_table('rate_hits')
