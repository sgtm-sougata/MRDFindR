"""initial schema

Revision ID: 0001_initial
Revises: 
Create Date: 2026-01-15 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'users',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('identifier', sa.String(), nullable=False, unique=True),
        sa.Column('createdAt', sa.String(), nullable=False),
        sa.Column('metadata', sa.Text()),
    )

    op.create_table(
        'threads',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('createdAt', sa.String(), nullable=False),
        sa.Column('userId', sa.String(), sa.ForeignKey('users.id')),
        sa.Column('name', sa.Text()),
        sa.Column('userIdentifier', sa.Text()),
        sa.Column('tags', sa.Text()),
        sa.Column('metadata', sa.Text()),
    )

    op.create_table(
        'steps',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('createdAt', sa.String(), nullable=False),
        sa.Column('threadId', sa.String(), sa.ForeignKey('threads.id')),
        sa.Column('type', sa.Text()),
        sa.Column('name', sa.Text()),
        sa.Column('output', sa.Text()),
        sa.Column('metadata', sa.Text()),
        sa.Column('parentId', sa.Text()),
        sa.Column('streaming', sa.Boolean()),
        sa.Column('input', sa.Text()),
        sa.Column('isError', sa.Boolean()),
        sa.Column('start', sa.Text()),
        sa.Column('end', sa.Text()),
        sa.Column('defaultOpen', sa.Boolean()),
        sa.Column('showInput', sa.Text()),
        sa.Column('generation', sa.Text()),
        sa.Column('waitForAnswer', sa.Boolean()),
        sa.Column('tags', sa.Text()),
        sa.Column('language', sa.Text()),
    )

    op.create_table(
        'elements',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('threadId', sa.String(), sa.ForeignKey('threads.id')),
        sa.Column('type', sa.Text()),
        sa.Column('chainlitKey', sa.Text()),
        sa.Column('url', sa.Text()),
        sa.Column('objectKey', sa.Text()),
        sa.Column('name', sa.Text()),
        sa.Column('display', sa.Text()),
        sa.Column('size', sa.Integer()),
        sa.Column('language', sa.Text()),
        sa.Column('page', sa.Integer()),
        sa.Column('forId', sa.Text()),
        sa.Column('mime', sa.Text()),
        sa.Column('props', sa.Text()),
    )

    op.create_table(
        'feedbacks',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('forId', sa.String(), sa.ForeignKey('steps.id')),
        sa.Column('value', sa.Text()),
        sa.Column('comment', sa.Text()),
    )


def downgrade() -> None:
    op.drop_table('feedbacks')
    op.drop_table('elements')
    op.drop_table('steps')
    op.drop_table('threads')
    op.drop_table('users')
