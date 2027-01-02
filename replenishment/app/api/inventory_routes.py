
from flask import Blueprint, request, jsonify, current_app
from sqlalchemy import or_, func
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import SKU, Store, InventoryStock
from app.services.replenishment import validate_stock_quantity


inventory_bp = Blueprint("inventory", __name__)


@inventory_bp.route("/api/v1/inventory", methods=["PUT"])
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
        on_hand = validate_stock_quantity("on_hand", data["on_hand"])
        on_order = validate_stock_quantity("on_order", data["on_order"])

        if max(on_hand, on_order) > 2147483647:
            raise ValueError("Stock quantity exceeds allowed limit")

    except (ValueError, OverflowError) as error:
        return jsonify({"error": str(error)}), 400

    if db.session.get(SKU, sku_id) is None:
        return jsonify({"error": "SKU not found"}), 404

    if db.session.get(Store, store_id) is None:
        return jsonify({"error": "Store not found"}), 404

    try:
        record = db.session.get(InventoryStock, (sku_id, store_id))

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

        return jsonify({"error": "Unable to update inventory"}), 500


@inventory_bp.route("/api/v1/inventory", methods=["GET"])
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


@inventory_bp.route("/api/v1/inventory/records", methods=["GET"])
def get_inventory_records():
    search = request.args.get("search", "").strip()
    store_id = request.args.get("store_id", "").strip()

    if len(search) > 100:
        return jsonify({"error": "Search must not exceed 100 characters"}), 400

    try:
        page = int(request.args.get("page", "1"))
        per_page = int(request.args.get("per_page", "20"))

        if page < 1:
            raise ValueError("Page must be greater than zero")

        if not 1 <= per_page <= 100:
            raise ValueError("Records per page must be between 1 and 100")

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    if store_id and db.session.get(Store, store_id) is None:
        return jsonify({"error": "Store not found"}), 404

    query = (
        db.session.query(
            InventoryStock,
            SKU.product_name,
            SKU.category,
            SKU.is_discontinued,
            Store.store_name
        )
        .join(SKU, InventoryStock.sku_id == SKU.sku_id)
        .join(Store, InventoryStock.store_id == Store.store_id)
    )

    if search:
        query = query.filter(
            or_(
                InventoryStock.sku_id.contains(search, autoescape=True),
                SKU.product_name.contains(search, autoescape=True)
            )
        )

    if store_id:
        query = query.filter(InventoryStock.store_id == store_id)

    total_records, total_on_hand, total_on_order = query.with_entities(
        func.count(InventoryStock.sku_id),
        func.coalesce(func.sum(InventoryStock.on_hand), 0),
        func.coalesce(func.sum(InventoryStock.on_order), 0)
    ).one()

    total_records = int(total_records)
    total_on_hand = int(total_on_hand)
    total_on_order = int(total_on_order)
    total_pages = (total_records + per_page - 1) // per_page

    records = []

    if page <= total_pages:
        rows = (
            query.order_by(
                InventoryStock.sku_id.asc(),
                InventoryStock.store_id.asc()
            )
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )

        for stock, product_name, category, is_discontinued, store_name in rows:
            records.append({
                "sku_id": stock.sku_id,
                "product_name": product_name,
                "category": category,
                "is_discontinued": is_discontinued,
                "store_id": stock.store_id,
                "store_name": store_name,
                "on_hand": stock.on_hand,
                "on_order": stock.on_order,
                "stock_position": stock.on_hand + stock.on_order,
                "updated_at": stock.updated_at.isoformat()
            })

    return jsonify({
        "records": records,
        "summary": {
            "total_records": total_records,
            "total_on_hand": total_on_hand,
            "total_on_order": total_on_order,
            "total_stock_position": total_on_hand + total_on_order
        },
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total_records": total_records,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0
        }
    }), 200
