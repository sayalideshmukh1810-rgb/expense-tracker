"""make category names unique case-insensitively

Revision ID: 30bd89394135
Revises: c32c34bc9577
Create Date: 2026-12-03 18:25:30.103167

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '30bd89394135'
down_revision: Union[str, Sequence[str], None] = 'c32c34bc9577'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint("uq_categories_user_name", "categories", type_="unique")
    op.create_index(
        "uq_categories_user_lower_name",
        "categories",
        ["user_id", sa.text("lower(name)")],
        unique=True,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("uq_categories_user_lower_name", table_name="categories")
    op.create_unique_constraint("uq_categories_user_name", "categories", ["user_id", "name"])
