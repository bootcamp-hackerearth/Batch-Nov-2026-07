
from app.extensions import db


class SalesFeatures(db.Model):
    __tablename__ = "sales_features"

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

    week_start = db.Column(
        db.Date,
        primary_key=True
    )

    lag_1w = db.Column(db.Numeric(10, 2), default=0)
    lag_4w = db.Column(db.Numeric(10, 2), default=0)
    lag_52w = db.Column(db.Numeric(10, 2), default=0)

    rolling_mean_4w = db.Column(db.Numeric(10, 2), default=0)

    week_of_year = db.Column(db.Integer, nullable=False)

    promo_flag = db.Column(db.Boolean, default=False)
    holiday_flag = db.Column(db.Boolean, default=False)
