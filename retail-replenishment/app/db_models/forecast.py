from app.extensions import db


class Forecast(db.Model):
    __tablename__ = "forecast"

    id = db.Column(db.Integer, primary_key=True)
    run_id = db.Column(db.String(36), nullable=False, index=True)
    sku_id = db.Column(db.String(50), db.ForeignKey("sku.sku_id"), nullable=False)
    store_id = db.Column(db.String(50), db.ForeignKey("store.store_id"), nullable=False)
    week_start = db.Column(db.Date, nullable=False)
    model = db.Column(db.String(80), nullable=False)
    units = db.Column(db.Float, nullable=False)
    provisional = db.Column(db.Boolean, nullable=False, default=True)

    __table_args__ = (
        db.UniqueConstraint("run_id", "sku_id", "store_id", "week_start", name="uq_forecast_run_sku_store_week"),
        db.CheckConstraint("units >= 0", name="ck_forecast_units_nonnegative"),
    )
