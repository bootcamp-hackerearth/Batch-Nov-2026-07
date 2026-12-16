from sqlalchemy.orm import validates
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

    week_start = db.Column(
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

    promo_flag = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    holiday_flag = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    __table_args__ = (
        db.CheckConstraint(
            "units >= 0",
            name="ck_sales_weekly_units"
        ),
        db.CheckConstraint(
            "WEEKDAY(week_start) = 0",
            name="ck_sales_weekly_monday"
        ).ddl_if(dialect="mysql"),
    )

    sku = db.relationship(
        "SKU",
        back_populates="weekly_sales"
    )

    store = db.relationship(
        "Store",
        back_populates="weekly_sales"
    )

    @validates("week_start")
    def validate_week_start(self, key, value):
        if value.weekday() != 0:
            raise ValueError(
                "Week start must be a Monday"
            )

        return value

    def to_dict(self):
        return {
            "sku_id": self.sku_id,
            "store_id": self.store_id,
            "week_start": self.week_start.isoformat(),
            "units": self.units,
            "net_sales": float(self.net_sales),
            "promo_flag": self.promo_flag,
            "holiday_flag": self.holiday_flag
        }

    def __repr__(self):
        return (
            f"<SalesWeekly {self.sku_id} "
            f"{self.store_id} {self.week_start}>"
        )