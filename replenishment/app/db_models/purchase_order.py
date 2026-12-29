from datetime import datetime, timezone
from uuid import uuid4

from app.extensions import db


def current_utc_time():
    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


class PurchaseOrder(db.Model):

    __tablename__ = "purchase_order"

    order_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    rec_id = db.Column(
        db.String(36),
        db.ForeignKey("replenishment_rec.rec_id"),
        nullable=False,
        unique=True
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
        nullable=False,
        default="placed"
    )

    placed_at = db.Column(
        db.DateTime,
        nullable=False,
        default=current_utc_time
    )

    received_at = db.Column(
        db.DateTime,
        nullable=True
    )

    recommendation = db.relationship(
        "ReplenishmentRec"
    )

    __table_args__ = (
        db.CheckConstraint(
            "order_qty > 0",
            name="ck_po_quantity"
        ),
        db.CheckConstraint(
            "order_value >= 0",
            name="ck_po_value"
        ),
        db.CheckConstraint(
            "status IN ('placed', 'received')",
            name="ck_po_status"
        ),
        db.CheckConstraint(
            "(status = 'placed' "
            "AND received_at IS NULL) OR "
            "(status = 'received' "
            "AND received_at IS NOT NULL)",
            name="ck_po_receipt"
        ),
        db.Index(
            "ix_po_sku_store_status",
            "sku_id",
            "store_id",
            "status"
        ),
    )

    def to_dict(self):
        return {
            "order_id": self.order_id,
            "rec_id": self.rec_id,
            "sku_id": self.sku_id,
            "store_id": self.store_id,
            "order_qty": self.order_qty,
            "order_value": float(self.order_value),
            "status": self.status,
            "placed_at": (
                self.placed_at.isoformat() + "Z"
            ),
            "received_at": (
                self.received_at.isoformat() + "Z"
                if self.received_at
                else None
            )
        }

    def __repr__(self):
        return (
            f"<PurchaseOrder {self.order_id} "
            f"{self.status}>"
        )