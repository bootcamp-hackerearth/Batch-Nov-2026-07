from app.extensions import db


class SalesWeekly(db.Model):
    __tablename__ = "sales_weekly"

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

    week_start = db.Column(db.Date, primary_key=True)

    units = db.Column(db.Integer, nullable=False)
    net_sales = db.Column(db.Numeric(12, 2))
    promo_flag = db.Column(db.Boolean, default=False)
    holiday_flag = db.Column(db.Boolean, default=False)