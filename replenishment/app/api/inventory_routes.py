
from flask import Blueprint, request, jsonify, current_app
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import SKU, Store, InventoryStock
from app.services.replenishment import validate_stock_quantity


inventory_bp = Blueprint("inventory", __name__)


@inventory_bp.route(
    "/api/v1/inventory",
    methods=["PUT"]
)
def update_inventory():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON body"}), 400

    required = ["sku_id", "store_id", "on_hand", "on_order"]

    if any(field not in data for field in required):
        return jsonify({"error": "Missing required fields"}), 400

    sku_id = data["sku_id"]
    store_id = data["store_id"]

    if not isinstance(sku_id, str) or not isinstance(store_id, str):
        return jsonify({"error": "Invalid SKU or store ID"}), 400

    sku_id = sku_id.strip()
    store_id = store_id.strip()

    if not sku_id or not store_id:
        return jsonify({"error": "SKU and store IDs are required"}), 400

    try:
        on_hand = validate_stock_quantity(
            "on_hand", data["on_hand"]
        )

        on_order = validate_stock_quantity(
            "on_order", data["on_order"]
        )

        if max(on_hand, on_order) > 2147483647:
            raise ValueError("Stock quantity exceeds allowed limit")

    except (ValueError, OverflowError) as error:
        return jsonify({"error": str(error)}), 400

    if db.session.get(SKU, sku_id) is None:
        return jsonify({"error": "SKU not found"}), 404

    if db.session.get(Store, store_id) is None:
        return jsonify({"error": "Store not found"}), 404

    try:
        record = db.session.get(
            InventoryStock,
            (sku_id, store_id)
        )

        if record is None:
            record = InventoryStock(
                sku_id=sku_id,
                store_id=store_id,
                on_hand=on_hand,
                on_order=on_order
            )

            db.session.add(record)

        else:
            record.on_hand = on_hand
            record.on_order = on_order
            record.updated_at = db.func.current_timestamp()

        db.session.commit()

        return jsonify({
            "sku_id": sku_id,
            "store_id": store_id,
            "on_hand": on_hand,
            "on_order": on_order
        }), 200

    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Inventory update failed")

        return jsonify({
            "error": "Unable to update inventory"
        }), 500


@inventory_bp.route(
    "/api/v1/inventory",
    methods=["GET"]
)
def get_inventory():
    records = InventoryStock.query.order_by(
        InventoryStock.sku_id,
        InventoryStock.store_id
    ).all()

    return jsonify([
        {
            "sku_id": record.sku_id,
            "store_id": record.store_id,
            "on_hand": record.on_hand,
            "on_order": record.on_order,
            "updated_at": record.updated_at.isoformat()
        }
        for record in records
    ]), 200
