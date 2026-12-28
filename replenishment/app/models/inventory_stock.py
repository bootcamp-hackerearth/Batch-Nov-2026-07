from app.extensions import db


class InventoryStock(db.Model):

    __tablename__ = "inventory_stock"

    __table_args__ = (
        db.CheckConstraint(
            "on_hand >= 0",
            name="chk_inventory_on_hand"
        ),
        db.CheckConstraint(
            "on_order >= 0",
            name="chk_inventory_on_order"
        )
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

    on_hand = db.Column(
        db.Integer,
        nullable=False
    )

    on_order = db.Column(
        db.Integer,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.current_timestamp(),
        onupdate=db.func.current_timestamp()
    )