import uuid

from flask import Blueprint, request, jsonify

from app.extensions import db
from app.models import ForecastRun
from app.models import ForecastRun, Forecast, SKU, Store
forecast_bp = Blueprint("forecasts", __name__)


@forecast_bp.route("/api/v1/forecasts/runs", methods=["POST"])
def start_forecast_run():

    data = request.get_json()

    if not data:
        return jsonify({"error": "Request body is required"}), 400

    horizon_weeks = data.get("horizon_weeks", 8)

    if not isinstance(horizon_weeks, int) or horizon_weeks <= 0:
        return jsonify({"error": "horizon_weeks must be a positive integer"}), 400

    # Check whether another forecast run is in progress
    active_run = ForecastRun.query.filter(
        ForecastRun.status.in_(["queued", "running"])
    ).first()

    if active_run:
        return jsonify({
            "error": "A forecast run is already in progress"
        }), 409

    # Generate a unique run ID
    run_id = str(uuid.uuid4())

    new_run = ForecastRun(
        run_id=run_id,
        status="queued",
        horizon_weeks=horizon_weeks
    )

    db.session.add(new_run)
    db.session.commit()

    return jsonify({
        "run_id": run_id,
        "status": "queued"
    }), 202
    
@forecast_bp.route("/api/v1/forecasts", methods=["GET"])
def get_forecasts():

    sku_id = request.args.get("sku_id")
    store_id = request.args.get("store_id")

    if not sku_id or not store_id:
        return jsonify({
            "error": "sku_id and store_id are required"
        }), 400

    # Check whether the SKU exists
    sku = SKU.query.filter_by(sku_id=sku_id).first()

    if not sku:
        return jsonify({"error": "SKU not found"}), 404

    # Check whether the store exists
    store = Store.query.filter_by(store_id=store_id).first()

    if not store:
        return jsonify({"error": "Store not found"}), 404

    # Retrieve forecast records
    forecasts = Forecast.query.filter_by(
        sku_id=sku_id,
        store_id=store_id
    ).order_by(Forecast.week_start).all()

    result = []

    for forecast in forecasts:
        result.append({
            "week_start": forecast.week_start.isoformat(),
            "model": forecast.model,
            "units": float(forecast.units),
            "provisional": bool(forecast.provisional)
        })

    return jsonify(result), 200