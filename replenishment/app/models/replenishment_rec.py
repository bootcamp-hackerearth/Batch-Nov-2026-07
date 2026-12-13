from app.extensions import db


class ReplenishmentRec(db.Model):
    __tablename__ = "replenishment_rec"

    rec_id = db.Column(db.String(36), primary_key=True)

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
        server_default=db.func.current_timestamp()
    )

    reorder_point = db.Column(db.Numeric(10, 2), nullable=False)
    safety_stock = db.Column(db.Numeric(10, 2), nullable=False)
    order_qty = db.Column(db.Integer, nullable=False)
    order_value = db.Column(db.Numeric(14, 2), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    drivers = db.Column(db.JSON)