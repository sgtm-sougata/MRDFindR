"""relax NOT NULL on threads.createdAt for Chainlit upserts

Revision ID: 0002_relax_threads_createdat
Revises: 0001_initial
Create Date: 2026-01-15 00:00:00.000001

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.engine import Connection

# revision identifiers, used by Alembic.
revision = '0002_relax_threads_createdat'
down_revision = '0001_initial'
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn: Connection = op.get_bind()
    # SQLite can't drop NOT NULL inline; recreate table pattern
    conn.exec_driver_sql("PRAGMA foreign_keys=OFF;")

    # Create new table without NOT NULL on createdAt
    op.create_table(
        'threads_tmp',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('createdAt', sa.String(), nullable=True),  # relaxed
        sa.Column('userId', sa.String(), sa.ForeignKey('users.id')),
        sa.Column('name', sa.Text()),
        sa.Column('userIdentifier', sa.Text()),
        sa.Column('tags', sa.Text()),
        sa.Column('metadata', sa.Text()),
    )

    # Copy data from old table
    conn.exec_driver_sql(
        "INSERT INTO threads_tmp (id, createdAt, userId, name, userIdentifier, tags, metadata) "
        "SELECT id, createdAt, userId, name, userIdentifier, tags, metadata FROM threads;"
    )

    # Drop old table and rename new
    op.drop_table('threads')
    op.rename_table('threads_tmp', 'threads')

    conn.exec_driver_sql("PRAGMA foreign_keys=ON;")


def downgrade() -> None:
    conn: Connection = op.get_bind()
    conn.exec_driver_sql("PRAGMA foreign_keys=OFF;")

    # Recreate original table with NOT NULL
    op.create_table(
        'threads_orig',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('createdAt', sa.String(), nullable=False),
        sa.Column('userId', sa.String(), sa.ForeignKey('users.id')),
        sa.Column('name', sa.Text()),
        sa.Column('userIdentifier', sa.Text()),
        sa.Column('tags', sa.Text()),
        sa.Column('metadata', sa.Text()),
    )

    # Copy back rows where createdAt is present; rows without createdAt cannot be restored under NOT NULL
    conn.exec_driver_sql(
        "INSERT INTO threads_orig (id, createdAt, userId, name, userIdentifier, tags, metadata) "
        "SELECT id, createdAt, userId, name, userIdentifier, tags, metadata FROM threads WHERE createdAt IS NOT NULL;"
    )

    op.drop_table('threads')
    op.rename_table('threads_orig', 'threads')

    conn.exec_driver_sql("PRAGMA foreign_keys=ON;")
