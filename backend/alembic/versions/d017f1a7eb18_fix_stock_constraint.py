"""fix stock constraint

Revision ID: d017f1a7eb18
Revises: 00896765ed12
Create Date: 2026-12-09 22:40:18.801745

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd017f1a7eb18'
down_revision: Union[str, Sequence[str], None] = '00896765ed12'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("check_product_stock_quantity", "products", type_="check")
    op.create_check_constraint(
        "check_product_stock_quantity", "products", "stock_quantity >= 0"
    )


def downgrade() -> None:
    op.drop_constraint("check_product_stock_quantity", "products", type_="check")
    op.create_check_constraint(
        "check_product_stock_quantity", "products", "stock_quantity > 0"
    )
