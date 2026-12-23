"""turn complaints into city reports

Revision ID: 3f1c9a7b52de
Revises: 805352f8f688
Create Date: 2026-12-24 00:25:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3f1c9a7b52de'
down_revision: Union[str, Sequence[str], None] = '805352f8f688'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.rename_table('complaints', 'reports')
    # The old fields belong to the first project idea. Their values are deleted
    op.drop_column('reports', 'account_id')
    op.drop_column('reports', 'region')
    op.drop_column('reports', 'affected_service')
    op.add_column('reports', sa.Column('place', sa.String(length=300), nullable=True))
    # Old rows have no category and no danger, so they get a neutral value once
    op.add_column('reports', sa.Column('category', sa.String(length=100), nullable=False, server_default='Sonstiges'))
    op.add_column('reports', sa.Column('danger', sa.String(length=20), nullable=False, server_default='not clear'))
    # New rows must always say it themselves
    op.alter_column('reports', 'category', server_default=None)
    op.alter_column('reports', 'danger', server_default=None)


def downgrade() -> None:
    """Downgrade schema."""
    for name in ('danger', 'category', 'place'):
        op.drop_column('reports', name)
    for name in ('account_id', 'region', 'affected_service'):
        op.add_column('reports', sa.Column(name, sa.String(length=100), nullable=False, server_default='unknown'))
        op.alter_column('reports', name, server_default=None)
    op.rename_table('reports', 'complaints')
