from flask import Blueprint, request, jsonify, abort

from app.extensions import db
from app.db_models import SKU, SalesWeekly, Forecast, ForecastRun
from app.accuracy import calculate_wape


accuracy_bp = Blueprint(
    "accuracy",
    __name__,
    url_prefix="/api/v1/accuracy"
)


@accuracy_bp.route("", methods=["GET"])
def get_accuracy():

    category = request.args.get("category")

    if not category or not category.strip():
        abort(400, description="Category is required")

    category = category.strip()

    latest_run = ForecastRun.query.filter_by(
        status="completed"
    ).order_by(
        ForecastRun.created_at.desc()
    ).first()

    if latest_run is None:
        abort(404, description="No completed forecast run exists")

    records = db.session.query(
        Forecast,
        SalesWeekly.units
    ).join(
        SKU,
        Forecast.sku_id == SKU.sku_id
    ).join(
        SalesWeekly,
        (Forecast.sku_id == SalesWeekly.sku_id)
        & (Forecast.store_id == SalesWeekly.store_id)
        & (Forecast.week_start == SalesWeekly.week_start)
    ).filter(
        SKU.category == category,
        Forecast.run_id == latest_run.run_id
    ).all()

    baseline_records = {}
    model_records = {}

    for forecast, actual in records:

        key = (
            forecast.sku_id,
            forecast.store_id,
            forecast.week_start
        )

        values = (float(actual), float(forecast.units))

        if forecast.model == "baseline":
            baseline_records[key] = values

        elif forecast.model.startswith("lgbm_"):
            model_records[key] = values

    common_keys = sorted(
        baseline_records.keys() & model_records.keys()
    )

    holdout_weeks = sorted({
        key[2] for key in common_keys
    })[-8:]

    if len(holdout_weeks) < 8:
        abort(404, description="Insufficient holdout forecast data")

    common_keys = [
        key for key in common_keys
        if key[2] in holdout_weeks
    ]

    actual_values = []
    baseline_values = []
    model_values = []

    for key in common_keys:

        actual_values.append(baseline_records[key][0])
        baseline_values.append(baseline_records[key][1])
        model_values.append(model_records[key][1])

    baseline_wape = calculate_wape(
        actual_values,
        baseline_values
    )

    model_wape = calculate_wape(
        actual_values,
        model_values
    )

    accepted = (
        baseline_wape is not None
        and model_wape is not None
        and model_wape < baseline_wape
    )

    return jsonify({
        "baseline_wape": (
            round(baseline_wape, 1)
            if baseline_wape is not None
            else None
        ),
        "model_wape": (
            round(model_wape, 1)
            if model_wape is not None
            else None
        ),
        "accepted": accepted
    }), 200
