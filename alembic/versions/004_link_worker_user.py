"""Link workers to user accounts for authenticated worker access.

Revision ID: 004_link_worker_user
Revises: 003_add_crew_management
Create Date: 2026-12-01 20:50:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from app.models.base import GUID

revision: str = '004_link_worker_user'
down_revision: Union[str, None] = '003_add_crew_management'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('workers', sa.Column('user_id', GUID(), nullable=True))
    op.create_index('ix_workers_user_id', 'workers', ['user_id'], unique=True)
    op.create_foreign_key(
        'fk_workers_user_id_users',
        'workers',
        'users',
        ['user_id'],
        ['id'],
        ondelete='SET NULL',
    )


def downgrade() -> None:
    op.drop_constraint('fk_workers_user_id_users', 'workers', type_='foreignkey')
    op.drop_index('ix_workers_user_id', table_name='workers')
    op.drop_column('workers', 'user_id')
