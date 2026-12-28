from app.extensions import db


class SalesDaily(db.Model):
    __tablename__ = "sales_daily"

    __table_args__ = (
        db.CheckConstraint(
            "units >= 0",
            name="chk_daily_sales_units"
        ),
        db.CheckConstraint(
            "net_sales >= 0",
            name="chk_daily_net_sales"
        ),
    )

    sku_id = db.Column(
        db.String(50),
        db.ForeignKey("sku.sku_id"),
        primary_key=True
    )

    store_id = db.Column(
        db.String(50),
        db.ForeignKey("store.store_id"),
        primary_key=True
    )

    sale_date = db.Column(
        db.Date,
        primary_key=True
    )

    units = db.Column(
        db.Integer,
        nullable=False
    )

    net_sales = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )