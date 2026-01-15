"""add password_hash to users

Revision ID: 0003_add_user_password_hash
Revises: 0002_relax_threads_createdat
Create Date: 2026-01-15 00:00:00.000002

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0003_add_user_password_hash'
down_revision = '0002_relax_threads_createdat'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # SQLite supports ADD COLUMN
    op.add_column('users', sa.Column('password_hash', sa.Text()))


def downgrade() -> None:
    # SQLite cannot drop column easily; recreate table would be needed.
    # For simplicity, we leave the column in downgrade (no-op).
    pass
