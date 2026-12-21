from app.extensions import db


class ReplenishmentRec(db.Model):
    __tablename__ = "replenishment_rec"

    rec_id = db.Column(db.Integer, primary_key=True)
    sku_id = db.Column(db.String(50), db.ForeignKey("sku.sku_id"), nullable=False)
    store_id = db.Column(db.String(50), db.ForeignKey("store.store_id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
    reorder_point = db.Column(db.Float, nullable=False)
    safety_stock = db.Column(db.Float, nullable=False)
    order_qty = db.Column(db.Integer, nullable=False)
    order_value = db.Column(db.Numeric(14, 2), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="pending")
    drivers = db.Column(db.JSON, nullable=False, default=dict)

    __table_args__ = (
        db.CheckConstraint("reorder_point >= 0", name="ck_rec_reorder_point_nonnegative"),
        db.CheckConstraint("safety_stock >= 0", name="ck_rec_safety_stock_nonnegative"),
        db.CheckConstraint("order_qty >= 0", name="ck_rec_order_qty_nonnegative"),
        db.CheckConstraint("order_value >= 0", name="ck_rec_order_value_nonnegative"),
    )
