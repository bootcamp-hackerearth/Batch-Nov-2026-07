from io import StringIO

from flask import jsonify, request

from app.api import api
from app.services.sales_import import import_sales
from app.services.forecast_service import start_forecast_run

from app.services.forecast_service import (
    start_forecast_run,
    get_forecasts,
)

@api.route("/sales/import", methods=["POST"])
def sales_import():
    """Import sales data from an uploaded CSV file."""

    if "file" not in request.files:
        return jsonify({"error": "CSV file is required"}), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({"error": "No file selected"}), 400

    csv_content = file.read().decode("utf-8-sig")
    csv_file = StringIO(csv_content)

    try:
        result = import_sales(csv_file)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(result), 200

@api.route("/forecasts/runs", methods=["POST"])
def create_forecast_run():
    """Start a new forecast run."""

    data = request.get_json()

    if not data or "horizon_weeks" not in data:
        return jsonify({"error": "horizon_weeks is required"}), 400

    horizon_weeks = data["horizon_weeks"]

    if not isinstance(horizon_weeks, int) or isinstance(horizon_weeks, bool):
        return jsonify({"error": "horizon_weeks must be an integer"}), 400

    run = start_forecast_run(horizon_weeks)

    if run is None:
        return jsonify({"error": "A forecast run is already in progress"}), 409

    return jsonify({
        "run_id": run.run_id,
        "status": run.status,
    }), 202

@api.route("/forecasts", methods=["GET"])
def list_forecasts():
    """Retrieve forecasts with optional SKU and store filters."""

    sku_id = request.args.get("sku_id")
    store_id = request.args.get("store_id")

    forecasts = get_forecasts(
        sku_id=sku_id,
        store_id=store_id,
    )

    if forecasts is None:
        return jsonify({"error": "SKU or store not found"}), 404

    result = [
        {
            "week_start": forecast.week_start.isoformat(),
            "model": forecast.model,
            "units": float(forecast.units),
            "provisional": forecast.provisional,
        }
        for forecast in forecasts
    ]

    return jsonify(result), 200