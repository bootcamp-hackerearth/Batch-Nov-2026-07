from io import StringIO

from flask import g, jsonify, request

from app.api import api
from app.services.returns_import import import_returns
from app.services.sales_import import import_sales

from app.services.forecast_service import (
    start_forecast_run,
    get_forecasts,
)

from app.services.accuracy_service import get_accuracy, get_holdout_series

from app.services.recommendation_service import (
    get_recommendations,
    decide_recommendation,
)


@api.route("/sales/import", methods=["POST"])
def sales_import():
    """Import sales data from an uploaded CSV file."""

    if "file" not in request.files:
        return jsonify({"error": "CSV file is required"}), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({"error": "No file selected"}), 400

    try:
        csv_content = file.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        return jsonify({"error": "File must be UTF-8 encoded"}), 400
    csv_file = StringIO(csv_content)

    try:
        result = (import_returns if request.form.get("returns") == "true" else import_sales)(csv_file)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(result), 200


@api.route("/forecasts/runs", methods=["POST"])
def create_forecast_run():
    """Start a new forecast run."""

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or "horizon_weeks" not in data:
        return jsonify({"error": "horizon_weeks is required"}), 400

    horizon_weeks = data["horizon_weeks"]

    if not isinstance(horizon_weeks, int) or isinstance(horizon_weeks, bool):
        return jsonify({"error": "horizon_weeks must be an integer"}), 400

    # recommendations need 8 weeks; more than a year is not meaningful
    if not 8 <= horizon_weeks <= 52:
        return jsonify({"error": "horizon_weeks must be between 8 and 52"}), 400

    run = start_forecast_run(horizon_weeks)

    if run is None:
        return jsonify({"error": "A forecast run is already in progress"}), 409

    return jsonify({
        "run_id": run.run_id,
        "status": "queued",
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


@api.route("/accuracy", methods=["GET"])
def accuracy_report():
    """Retrieve forecast accuracy by category."""

    category = request.args.get("category")

    report = get_accuracy(category)

    if report is None:
        return jsonify({"error": "No forecast run exists"}), 404

    return jsonify(report), 200


@api.route("/recommendations", methods=["GET"])
def list_recommendations():
    """Retrieve replenishment recommendations by status."""

    status = request.args.get("status", "pending")

    recommendations = get_recommendations(status)

    if recommendations is None:
        return jsonify({"error": "Unknown recommendation status"}), 400

    result = [
        {
            "rec_id": rec.rec_id,
            "sku_id": rec.sku_id,
            "store_id": rec.store_id,
            "order_qty": rec.order_qty,
            "order_value": float(rec.order_value),
            "drivers": rec.drivers,
            "status": rec.status,
        }
        for rec in recommendations
    ]

    return jsonify(result), 200


@api.route("/recommendations/<rec_id>/decision", methods=["POST"])
def recommendation_decision(rec_id):
    """Approve or reject a pending replenishment recommendation."""

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Request body is required"}), 400

    approver = (
        g.user_id or request.headers.get("X-User-Id") or data.get("approver") or "unidentified"
    )
    decision = data.get("decision")
    reason = data.get("reason")

    if not isinstance(decision, str) or not decision:
        return jsonify({
            "error": "decision is required"
        }), 400

    result = decide_recommendation(
        rec_id=rec_id,
        approver=approver,
        decision=decision,
        reason=reason,
    )

    if result == "not_found":
        return jsonify({"error": "Recommendation not found"}), 404

    if result == "not_pending":
        return jsonify({
            "error": "Recommendation is not pending"
        }), 409

    if result == "invalid_decision":
        return jsonify({"error": "Invalid decision"}), 400

    if result == "reason_required":
        return jsonify({
            "error": "A reason is required for rejection"
        }), 400

    return jsonify({
        "message": "Recommendation decision recorded",
        "rec_id": rec_id,
        "status": "approved" if decision == "approve" else "rejected",
    }), 200


@api.route("/accuracy/series", methods=["GET"])
def accuracy_series():
    """Weekly actual and forecast totals for the holdout weeks."""
    return jsonify(get_holdout_series(request.args.get("category", "")))
