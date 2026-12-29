"""returns feed table

Revision ID: c3d4e5f6a7b8
Revises: b7c8d9e0f1a2
"""
from alembic import op
import sqlalchemy as sa

revision = "c3d4e5f6a7b8"
down_revision = "b7c8d9e0f1a2"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "sales_return",
        sa.Column("sku_id", sa.String(50), primary_key=True),
        sa.Column("store_id", sa.String(50), primary_key=True),
        sa.Column("return_date", sa.Date(), primary_key=True),
        sa.Column("units", sa.Integer(), nullable=False),
        sa.Column("net_sales", sa.Numeric(12, 2), nullable=False),
        sa.CheckConstraint("units < 0", name=op.f("ck_sales_return_units")),
        sa.ForeignKeyConstraint(["sku_id"], ["sku.sku_id"],
                                name=op.f("fk_sales_return_sku_id_sku")),
        sa.ForeignKeyConstraint(["store_id"], ["store.store_id"],
                                name=op.f("fk_sales_return_store_id_store")),
    )


def downgrade():
    op.drop_table("sales_return")
