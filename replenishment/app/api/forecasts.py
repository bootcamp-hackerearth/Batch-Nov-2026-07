from flask import Blueprint, request, jsonify, abort

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import defer

from app.extensions import db
from app.db_models import SKU, Store, Forecast, ForecastRun

from app.accuracy.storage import get_latest_completed_run


forecasts_bp = Blueprint(
    "forecasts",
    __name__,
    url_prefix="/api/v1/forecasts"
)


@forecasts_bp.route("/runs", methods=["POST"])
def start_forecast_run():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        abort(400, description="Valid JSON is required")

    horizon_weeks = data.get("horizon_weeks")

    if type(horizon_weeks) is not int or horizon_weeks != 8:
        abort(400, description="Horizon weeks must be 8")

    active_run = ForecastRun.query.filter_by(
        active_slot=1
    ).first()

    if active_run:
        abort(
            409,
            description="A forecast run is already in progress"
        )

    new_run = ForecastRun(
        horizon_weeks=horizon_weeks,
        status="queued",
        active_slot=1
    )

    try:
        db.session.add(new_run)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        if ForecastRun.query.filter_by(
            active_slot=1
        ).first():
            abort(
                409,
                description="A forecast run is already in progress"
            )

        abort(
            500,
            description="Unable to create forecast run"
        )

    except SQLAlchemyError:
        db.session.rollback()

        abort(
            500,
            description="Unable to create forecast run"
        )

    return jsonify(new_run.to_dict()), 202


@forecasts_bp.route("", methods=["GET"])
def get_forecasts():

    sku_id = request.args.get("sku_id")
    store_id = request.args.get("store_id")
    run_id = request.args.get("run_id")

    include_explanations = (
        request.args.get(
            "include_explanations", "false"
        ).lower() == "true"
    )

    if not sku_id or not store_id:
        abort(
            400,
            description="SKU ID and store ID are required"
        )

    sku = db.session.get(SKU, sku_id)

    if sku is None:
        abort(404, description="Unknown SKU")

    store = db.session.get(Store, store_id)

    if store is None:
        abort(404, description="Unknown store")

    query = Forecast.query.filter_by(
        sku_id=sku_id,
        store_id=store_id
    )

    if run_id:
        query = query.filter_by(run_id=run_id)

    else:
        latest_run = get_latest_completed_run()

        if latest_run:
            query = query.filter_by(
                run_id=latest_run.run_id
            )

        elif ForecastRun.query.first() is not None:
            return jsonify([]), 200

    if not include_explanations:
        query = query.options(
            defer(Forecast.explanation)
        )

    forecasts = query.order_by(
        Forecast.week_start,
        Forecast.model
    ).all()

    result = []

    for forecast in forecasts:
        item = {
            "week_start": forecast.week_start.isoformat(),
            "model": forecast.model,
            "units": float(forecast.units),
            "provisional": forecast.provisional
        }

        if include_explanations:
            item["explanation"] = forecast.explanation

        result.append(item)

    return jsonify(result), 200

# Register forecast comparison route
from app.api import comparison
