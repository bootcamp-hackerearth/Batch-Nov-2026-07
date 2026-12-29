"""promotion and holiday calendar, forecast holdout marker

Revision ID: b7c8d9e0f1a2
Revises: a1f2c3d4e5f6
"""
from alembic import op
import sqlalchemy as sa

revision = "b7c8d9e0f1a2"
down_revision = "a1f2c3d4e5f6"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "promotion",
        sa.Column("promo_id", sa.Integer(), primary_key=True),
        sa.Column("sku_id", sa.String(50), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(["sku_id"], ["sku.sku_id"],
                                name=op.f("fk_promotion_sku_id_sku")),
    )
    op.create_table(
        "holiday",
        sa.Column("holiday_date", sa.Date(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
    )
    op.add_column("forecast", sa.Column(
        "is_holdout", sa.Boolean(), server_default=sa.text("0"), nullable=False))


def downgrade():
    op.drop_column("forecast", "is_holdout")
    op.drop_table("holiday")
    op.drop_table("promotion")
