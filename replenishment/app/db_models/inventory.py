from app.extensions import db

class Inventory(db.Model):
    __tablename__ = "inventory"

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

    on_hand = db.Column(
        db.Integer, nullable=False, default=0
    )

    on_order = db.Column(
        db.Integer, nullable=False, default=0
    )

    __table_args__ = (
        db.CheckConstraint(
            "on_hand >= 0",
            name="ck_inventory_on_hand"
        ),
        db.CheckConstraint(
            "on_order >= 0",
            name="ck_inventory_on_order"
        ),
    )