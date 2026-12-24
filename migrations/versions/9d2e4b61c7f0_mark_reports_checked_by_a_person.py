"""mark reports checked by a person

Revision ID: 9d2e4b61c7f0
Revises: 3f1c9a7b52de
Create Date: 2026-12-24 01:45:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9d2e4b61c7f0'
down_revision: Union[str, Sequence[str], None] = '3f1c9a7b52de'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # For old rows nobody knows whether a person checked them, so they get "false" once
    op.add_column('reports', sa.Column('checked_by_person', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.alter_column('reports', 'checked_by_person', server_default=None)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('reports', 'checked_by_person')
