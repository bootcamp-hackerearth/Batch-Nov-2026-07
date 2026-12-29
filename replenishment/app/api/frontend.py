from flask import Blueprint, jsonify, request, abort
from sqlalchemy import func, or_

from app.extensions import db

from app.db_models import (
    SKU,
    Store,
    Inventory,
    SalesDaily,
    SalesWeekly,
    Forecast,
    ForecastRun,
    ReplenishmentRec,
    Approval
)

from app.accuracy.storage import get_latest_completed_run


frontend_bp = Blueprint(
    "frontend",
    __name__,
    url_prefix="/api/v1"
)


@frontend_bp.get("/products")
def get_products():
    query = SKU.query

    category = request.args.get("category")
    search = request.args.get("search")

    if category:
        query = query.filter_by(category=category)

    if search:
        query = query.filter(
            or_(
                SKU.product_name.contains(
                    search, autoescape=True
                ),
                SKU.sku_id.contains(
                    search, autoescape=True
                )
            )
        )

    products = query.order_by(SKU.sku_id).all()

    return jsonify([
        product.to_dict()
        for product in products
    ])


@frontend_bp.get("/stores")
def get_stores():
    stores = Store.query.order_by(
        Store.store_id
    ).all()

    return jsonify([
        store.to_dict()
        for store in stores
    ])


@frontend_bp.get("/dashboard")
def get_dashboard():
    latest_run = get_latest_completed_run()

    forecast_count = 0

    if latest_run:
        forecast_count = Forecast.query.filter_by(
            run_id=latest_run.run_id
        ).count()

    daily_count, units, revenue = db.session.query(
        func.count(SalesDaily.sale_date),
        func.coalesce(func.sum(SalesDaily.units), 0),
        func.coalesce(func.sum(SalesDaily.net_sales), 0)
    ).one()

    status_counts = dict(
        db.session.query(
            ReplenishmentRec.status,
            func.count(ReplenishmentRec.rec_id)
        ).group_by(
            ReplenishmentRec.status
        ).all()
    )

    return jsonify({
        "products": SKU.query.count(),
        "stores": Store.query.count(),
        "inventory_records": Inventory.query.count(),
        "daily_sales_records": daily_count,
        "weekly_sales_records": SalesWeekly.query.count(),
        "total_units": int(units),
        "total_revenue": float(revenue),
        "forecast_records": forecast_count,
        "pending_approvals": status_counts.get(
            "pending", 0
        ),
        "auto_approved": status_counts.get(
            "auto_approved", 0
        ),
        "latest_run_id": (
            latest_run.run_id if latest_run else None
        )
    })


@frontend_bp.get("/sales")
def get_sales():
    query = SalesWeekly.query

    sku_id = request.args.get("sku_id")
    store_id = request.args.get("store_id")

    if sku_id:
        query = query.filter_by(sku_id=sku_id)

    if store_id:
        query = query.filter_by(store_id=store_id)

    page = request.args.get("page", 1, type=int)

    per_page = request.args.get(
        "per_page", 25, type=int
    )

    if page < 1 or not 1 <= per_page <= 100:
        abort(400, description="Invalid pagination")

    pagination = query.order_by(
        SalesWeekly.week_start.desc(),
        SalesWeekly.sku_id,
        SalesWeekly.store_id
    ).paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )

    return jsonify({
        "items": [
            row.to_dict()
            for row in pagination.items
        ],
        "page": pagination.page,
        "pages": pagination.pages,
        "total": pagination.total
    })


@frontend_bp.get("/forecasts/runs/<string:run_id>")
def get_run_status(run_id):
    run = db.session.get(ForecastRun, run_id)

    if run is None:
        abort(
            404,
            description="Forecast run not found"
        )

    count = Forecast.query.filter_by(
        run_id=run_id
    ).count()

    return jsonify({
        **run.to_dict(),
        "horizon_weeks": run.horizon_weeks,
        "forecast_records": count
    })


@frontend_bp.get("/approvals")
def get_approvals():
    rec_id = request.args.get("rec_id")

    query = Approval.query

    if rec_id:
        query = query.filter_by(rec_id=rec_id)

    approvals = query.order_by(
        Approval.decided_at.desc()
    ).all()

    return jsonify([
        approval.to_dict()
        for approval in approvals
    ])

# Register inventory and purchase order routes
from app.api import orders
