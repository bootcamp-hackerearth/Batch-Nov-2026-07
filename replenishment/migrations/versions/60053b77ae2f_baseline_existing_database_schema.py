
"""Create the initial RET-CP-01 database schema."""

from alembic import op
import sqlalchemy as sa

revision = "60053b77ae2f"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "sku",
        sa.Column("sku_id", sa.String(50), primary_key=True),
        sa.Column("category", sa.String(100), nullable=False),
        sa.Column("case_pack", sa.Integer()),
        sa.Column("moq", sa.Integer()),
        sa.Column("lead_time_days", sa.Integer()),
        sa.Column("unit_cost", sa.Numeric(12, 2)),
        sa.CheckConstraint("case_pack >= 1", name="check_case_pack"),
        sa.CheckConstraint("moq >= 0", name="check_moq"),
        sa.CheckConstraint(
            "lead_time_days BETWEEN 1 AND 60",
            name="check_lead_time",
        ),
    )

    op.create_table(
        "store",
        sa.Column("store_id", sa.String(50), primary_key=True),
        sa.Column("format", sa.String(20), nullable=False),
        sa.Column("region", sa.String(100), nullable=False),
    )

    op.create_table(
        "sales_weekly",
        sa.Column("sku_id", sa.String(50), sa.ForeignKey("sku.sku_id"), primary_key=True),
        sa.Column("store_id", sa.String(50), sa.ForeignKey("store.store_id"), primary_key=True),
        sa.Column("week_start", sa.Date(), primary_key=True),
        sa.Column("units", sa.Integer(), nullable=False),
        sa.Column("net_sales", sa.Numeric(12, 2), nullable=False),
        sa.Column("promo_flag", sa.Boolean(), nullable=False),
        sa.Column("holiday_flag", sa.Boolean(), nullable=False),
        sa.CheckConstraint("units >= 0", name="check_sales_units"),
    )

    op.create_table(
        "forecast",
        sa.Column("run_id", sa.String(36), primary_key=True),
        sa.Column("sku_id", sa.String(50), sa.ForeignKey("sku.sku_id"), primary_key=True),
        sa.Column("store_id", sa.String(50), sa.ForeignKey("store.store_id"), primary_key=True),
        sa.Column("week_start", sa.Date(), primary_key=True),
        sa.Column("model", sa.String(50), nullable=False),
        sa.Column("units", sa.Numeric(10, 2), nullable=False),
        sa.Column("provisional", sa.Boolean(), nullable=False),
    )

    op.create_table(
        "replenishment_rec",
        sa.Column("rec_id", sa.String(36), primary_key=True),
        sa.Column("sku_id", sa.String(50), sa.ForeignKey("sku.sku_id"), nullable=False),
        sa.Column("store_id", sa.String(50), sa.ForeignKey("store.store_id"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("reorder_point", sa.Numeric(10, 2), nullable=False),
        sa.Column("safety_stock", sa.Numeric(10, 2), nullable=False),
        sa.Column("order_qty", sa.Integer(), nullable=False),
        sa.Column("order_value", sa.Numeric(14, 2), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("drivers", sa.JSON(), nullable=False),
        sa.CheckConstraint("order_qty >= 0", name="check_order_qty"),
    )

    op.create_table(
        "approval",
        sa.Column("approval_id", sa.String(36), primary_key=True),
        sa.Column("rec_id", sa.String(36), sa.ForeignKey("replenishment_rec.rec_id"), nullable=False),
        sa.Column("approver", sa.String(100), nullable=False),
        sa.Column("decision", sa.String(20), nullable=False),
        sa.Column("reason", sa.Text()),
        sa.Column("decided_at", sa.DateTime(), nullable=False),
    )


def downgrade():
    op.drop_table("approval")
    op.drop_table("replenishment_rec")
    op.drop_table("forecast")
    op.drop_table("sales_weekly")
    op.drop_table("store")
    op.drop_table("sku")
