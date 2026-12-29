from flask import abort

from app.extensions import db

from app.db_models import (
    Inventory,
    PurchaseOrder,
    ReplenishmentRec
)

from app.db_models.purchase_order import (
    current_utc_time
)


def lock_inventory(sku_id, store_id):

    inventory = Inventory.query.filter_by(
        sku_id=sku_id,
        store_id=store_id
    ).with_for_update().first()

    if inventory is None:
        abort(
            404,
            description="Inventory record not found"
        )

    return inventory


def place_order(rec_id):

    try:
        reference = db.session.get(
            ReplenishmentRec,
            rec_id
        )

        if reference is None:
            abort(
                404,
                description="Recommendation not found"
            )

        inventory = lock_inventory(
            reference.sku_id,
            reference.store_id
        )

        recommendation = (
            ReplenishmentRec.query.filter_by(
                rec_id=rec_id
            ).populate_existing()
            .with_for_update().first()
        )

        if recommendation.status not in (
            "approved",
            "auto_approved"
        ):
            abort(
                409,
                description=(
                    "Recommendation must be approved"
                )
            )

        existing = PurchaseOrder.query.filter_by(
            rec_id=rec_id
        ).with_for_update().first()

        if existing is not None:
            abort(
                409,
                description="Order already exists"
            )

        order = PurchaseOrder(
            rec_id=recommendation.rec_id,
            sku_id=recommendation.sku_id,
            store_id=recommendation.store_id,
            order_qty=recommendation.order_qty,
            order_value=recommendation.order_value,
            status="placed"
        )

        inventory.on_order += order.order_qty

        db.session.add(order)
        db.session.flush()

        result = {
            "order": order.to_dict(),
            "inventory": inventory.to_dict()
        }

        db.session.commit()

        return result

    except Exception:
        db.session.rollback()
        raise


def receive_order(order_id):

    try:
        reference = db.session.get(
            PurchaseOrder,
            order_id
        )

        if reference is None:
            abort(
                404,
                description="Purchase order not found"
            )

        inventory = lock_inventory(
            reference.sku_id,
            reference.store_id
        )

        order = PurchaseOrder.query.filter_by(
            order_id=order_id
        ).populate_existing().with_for_update().first()

        if order.status != "placed":
            abort(
                409,
                description="Order already received"
            )

        if inventory.on_order < order.order_qty:
            abort(
                409,
                description=(
                    "Insufficient incoming inventory"
                )
            )

        inventory.on_order -= order.order_qty
        inventory.on_hand += order.order_qty

        order.status = "received"
        order.received_at = current_utc_time()

        db.session.flush()

        result = {
            "order": order.to_dict(),
            "inventory": inventory.to_dict()
        }

        db.session.commit()

        return result

    except Exception:
        db.session.rollback()
        raise