"""sku column comments and store format check

Revision ID: a1f2c3d4e5f6
Revises: 56f3802c255b
"""
from alembic import op
import sqlalchemy as sa

revision = "a1f2c3d4e5f6"
down_revision = "56f3802c255b"
branch_labels = None
depends_on = None

COLUMNS = [
    ("sku_id", sa.String(50), None, "unique product code"),
    ("category", sa.String(100), None, "used for model grouping"),
    ("case_pack", sa.Integer(), None, "must be 1 or more"),
    ("moq", sa.Integer(), sa.text("0"), "minimum order quantity, 0 if none"),
    ("lead_time_days", sa.Integer(), None, "1 to 60"),
    ("unit_cost", sa.Numeric(12, 2), None, "cost in INR"),
]


def _comments(add):
    for name, kind, default, comment in COLUMNS:
        op.alter_column(
            "sku", name, existing_type=kind, existing_nullable=False,
            existing_server_default=default,
            existing_comment=None if add else comment,
            comment=comment if add else None,
        )


def upgrade():
    # sku_id is referenced by foreign keys; a comment change keeps its type
    _comments(True)
    op.create_check_constraint(
        op.f("ck_store_format"), "store",
        "format IN ('flagship', 'standard', 'express')",
    )


def downgrade():
    op.drop_constraint(op.f("ck_store_format"), "store", type_="check")
    _comments(False)
