from flask import request, jsonify, abort

from app.api.frontend import frontend_bp
from app.api.validation import optional_store_id

from app.db_models import (
    Inventory,
    PurchaseOrder,
    SKU
)

from app.orders.service import (
    place_order,
    receive_order
)


@frontend_bp.get("/inventory")
def get_inventory():

    sku_id = request.args.get("sku_id")
    store_id = optional_store_id()

    query = Inventory.query.join(
        SKU,
        Inventory.sku_id == SKU.sku_id
    ).add_columns(
        SKU.product_name,
        SKU.category
    )

    if sku_id:
        query = query.filter(
            Inventory.sku_id == sku_id
        )

    if store_id:
        query = query.filter(
            Inventory.store_id == store_id
        )

    rows = query.order_by(
        Inventory.sku_id,
        Inventory.store_id
    ).all()

    result = []

    for inventory, product_name, category in rows:

        item = inventory.to_dict()

        item["product_name"] = product_name
        item["category"] = category

        result.append(item)

    return jsonify(result), 200


@frontend_bp.get("/orders")
def get_orders():

    status = request.args.get("status")
    sku_id = request.args.get("sku_id")
    store_id = optional_store_id()

    query = PurchaseOrder.query

    if status:
        if status not in ("placed", "received"):
            abort(
                400,
                description="Invalid order status"
            )

        query = query.filter_by(status=status)

    if sku_id:
        query = query.filter_by(sku_id=sku_id)

    if store_id:
        query = query.filter_by(store_id=store_id)

    orders = query.order_by(
        PurchaseOrder.placed_at.desc()
    ).all()

    return jsonify([
        order.to_dict()
        for order in orders
    ]), 200


@frontend_bp.post("/orders")
def create_order():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        abort(
            400,
            description="Valid JSON is required"
        )

    rec_id = data.get("rec_id")

    if not isinstance(rec_id, str):
        abort(
            400,
            description="Recommendation ID is required"
        )

    rec_id = rec_id.strip()

    if not rec_id:
        abort(
            400,
            description="Recommendation ID is required"
        )

    return jsonify(place_order(rec_id)), 201


@frontend_bp.post("/orders/<string:order_id>/receive")
def receive_purchase_order(order_id):

    return jsonify(
        receive_order(order_id)
    ), 200