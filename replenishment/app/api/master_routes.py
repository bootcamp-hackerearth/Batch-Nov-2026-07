
from flask import Blueprint, request, jsonify
from sqlalchemy import or_

from app.extensions import db
from app.models import SKU, Store

master_bp = Blueprint("master", __name__)


@master_bp.route("/api/v1/skus", methods=["GET"])
def get_skus():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()

    query = SKU.query.filter_by(is_discontinued=False)

    if search:
        query = query.filter(
            or_(
                SKU.sku_id.contains(search, autoescape=True),
                SKU.product_name.contains(search, autoescape=True)
            )
        )

    if category:
        query = query.filter(SKU.category == category)

    skus = query.order_by(SKU.sku_id).all()

    return jsonify([
        {
            "sku_id": sku.sku_id,
            "product_name": sku.product_name,
            "category": sku.category,
            "case_pack": sku.case_pack,
            "moq": sku.moq,
            "lead_time_days": sku.lead_time_days,
            "unit_cost": float(sku.unit_cost)
        }
        for sku in skus
    ]), 200


@master_bp.route("/api/v1/stores", methods=["GET"])
def get_stores():
    search = request.args.get("search", "").strip()
    region = request.args.get("region", "").strip()
    store_format = request.args.get("format", "").strip()

    query = Store.query

    if search:
        query = query.filter(
            or_(
                Store.store_id.contains(search, autoescape=True),
                Store.store_name.contains(search, autoescape=True)
            )
        )

    if region:
        query = query.filter(Store.region == region)

    if store_format:
        query = query.filter(Store.format == store_format)

    stores = query.order_by(Store.store_id).all()

    return jsonify([
        {
            "store_id": store.store_id,
            "store_name": store.store_name,
            "format": store.format,
            "region": store.region
        }
        for store in stores
    ]), 200


@master_bp.route("/api/v1/categories", methods=["GET"])
def get_categories():
    categories = (
        db.session.query(SKU.category)
        .filter(SKU.is_discontinued.is_(False))
        .distinct()
        .order_by(SKU.category)
        .all()
    )

    return jsonify([
        category[0] for category in categories
    ]), 200
