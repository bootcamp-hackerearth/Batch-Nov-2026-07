from sqlalchemy.orm import validates
from app.extensions import db


class Forecast(db.Model):
    __tablename__ = "forecast"

    run_id = db.Column(
        db.String(36),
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

    week_start = db.Column(
        db.Date,
        primary_key=True
    )

    model = db.Column(
        db.String(100),
        primary_key=True
    )

    units = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    provisional = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    explanation = db.Column(
        db.JSON,
        nullable=True
    )

    __table_args__ = (
        db.CheckConstraint(
            "units >= 0",
            name="ck_forecast_units"
        ),
    )

    sku = db.relationship("SKU")
    store = db.relationship("Store")

    @validates("model")
    def validate_model(self, key, value):
        if value == "baseline":
            return value

        if (
            isinstance(value, str)
            and value.startswith("lgbm_")
            and len(value) > 5
        ):
            return value

        raise ValueError("Invalid forecast model")

    @validates("week_start")
    def validate_week_start(self, key, value):
        if value.weekday() != 0:
            raise ValueError(
                "Week start must be a Monday"
            )

        return value

    def to_dict(self):
        return {
            "run_id": self.run_id,
            "sku_id": self.sku_id,
            "store_id": self.store_id,
            "week_start": self.week_start.isoformat(),
            "model": self.model,
            "units": float(self.units),
            "provisional": self.provisional,
            "explanation": self.explanation
        }

    def __repr__(self):
        return (
            f"<Forecast {self.sku_id} "
            f"{self.store_id} {self.week_start}>"
        )