from app.extensions import db


class Forecast(db.Model):
    __tablename__ = "forecast"

    run_id = db.Column(
    db.CHAR(36),
    db.ForeignKey("forecast_run.run_id"),
    primary_key=True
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

    week_start = db.Column(db.Date, primary_key=True)

    model = db.Column(db.String(50), nullable=False)
    units = db.Column(db.Numeric(10, 2), nullable=False)
    provisional = db.Column(db.Boolean, default=False)