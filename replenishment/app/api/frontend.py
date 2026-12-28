from flask import Blueprint, jsonify, request, abort

from sqlalchemy import func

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

from app.forecasting.features import load_weekly_sales

from app.forecasting.lightgbm_model import (
    load_categories,
    load_calendar
)

from app.accuracy.evaluation import evaluate_models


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
            db.or_(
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
    stores = Store.query.order_by(Store.store_id).all()

    return jsonify([
        store.to_dict()
        for store in stores
    ])


@frontend_bp.get("/dashboard")
def get_dashboard():
    latest_run = ForecastRun.query.filter_by(
        status="completed"
    ).order_by(
        ForecastRun.created_at.desc()
    ).first()

    forecast_count = 0

    if latest_run:
        forecast_count = Forecast.query.filter_by(
            run_id=latest_run.run_id
        ).count()

    revenue = db.session.query(
        func.sum(SalesDaily.net_sales)
    ).scalar() or 0

    units = db.session.query(
        func.sum(SalesDaily.units)
    ).scalar() or 0

    pending = ReplenishmentRec.query.filter_by(
        status="pending"
    ).count()

    auto_approved = ReplenishmentRec.query.filter_by(
        status="auto_approved"
    ).count()

    return jsonify({
        "products": SKU.query.count(),
        "stores": Store.query.count(),
        "inventory_records": Inventory.query.count(),
        "daily_sales_records": SalesDaily.query.count(),
        "weekly_sales_records": SalesWeekly.query.count(),
        "total_units": int(units),
        "total_revenue": float(revenue),
        "forecast_records": forecast_count,
        "pending_approvals": pending,
        "auto_approved": auto_approved,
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
        abort(404, description="Forecast run not found")

    count = Forecast.query.filter_by(
        run_id=run_id
    ).count()

    return jsonify({
        **run.to_dict(),
        "horizon_weeks": run.horizon_weeks,
        "forecast_records": count
    })


@frontend_bp.get("/accuracy/holdout")
def get_holdout_accuracy():
    category = request.args.get("category")

    history = load_weekly_sales()
    categories = load_categories()
    promotions, holidays = load_calendar()

    try:
        results, comparison = evaluate_models(
            history,
            categories,
            promotions,
            holidays
        )

    except ValueError as error:
        abort(422, description=str(error))

    if category:
        results = results[
            results["category"] == category
        ]

        if results.empty:
            abort(404, description="Category not found")

    records = results.astype(object).where(
        results.notna(), None
    ).to_dict(orient="records")

    return jsonify({
        "holdout_weeks": 8,
        "evaluation_type": "historical_holdout",
        "categories": records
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