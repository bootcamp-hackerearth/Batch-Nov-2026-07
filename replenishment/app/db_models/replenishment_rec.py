from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import validates
from app.extensions import db


def current_utc_time():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ReplenishmentRec(db.Model):
    __tablename__ = "replenishment_rec"

    rec_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    sku_id = db.Column(
        db.String(50),
        db.ForeignKey("sku.sku_id"),
        nullable=False
    )

    store_id = db.Column(
        db.String(50),
        db.ForeignKey("store.store_id"),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=current_utc_time
    )

    reorder_point = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    safety_stock = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    order_qty = db.Column(
        db.Integer,
        nullable=False
    )

    order_value = db.Column(
        db.Numeric(14, 2),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False
    )

    drivers = db.Column(
        db.JSON,
        nullable=False,
        default=list
    )

    __table_args__ = (
        db.CheckConstraint(
            "reorder_point >= 0",
            name="ck_rec_reorder_point"
        ),
        db.CheckConstraint(
            "safety_stock >= 0",
            name="ck_rec_safety_stock"
        ),
        db.CheckConstraint(
            "order_qty > 0",
            name="ck_rec_order_qty"
        ),
        db.CheckConstraint(
            "order_value >= 0",
            name="ck_rec_order_value"
        ),
        db.CheckConstraint(
            "status IN ('pending', 'approved', "
            "'rejected', 'auto_approved')",
            name="ck_rec_status"
        ),
    )

    sku = db.relationship("SKU")

    store = db.relationship("Store")

    @validates("drivers")
    def validate_drivers(self, key, value):
        if not isinstance(value, list):
            raise ValueError(
                "Drivers must be a list"
            )

        if not all(
            isinstance(item, str) for item in value
        ):
            raise ValueError(
                "Each driver must be a string"
            )

        return value

    def to_dict(self):
        return {
            "rec_id": self.rec_id,
            "sku_id": self.sku_id,
            "store_id": self.store_id,
            "created_at": self.created_at.replace(
                tzinfo=timezone.utc
            ).isoformat(),
            "reorder_point": float(self.reorder_point),
            "safety_stock": float(self.safety_stock),
            "order_qty": self.order_qty,
            "order_value": float(self.order_value),
            "status": self.status,
            "drivers": self.drivers
        }

    def __repr__(self):
        return (
            f"<ReplenishmentRec {self.rec_id} "
            f"{self.status}>"
        )
