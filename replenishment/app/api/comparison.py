from flask import request, jsonify, abort

from sqlalchemy.orm import defer

from app.extensions import db

from app.db_models import (
    SKU,
    Store,
    Forecast,
    ForecastRun
)

from app.api.forecasts import forecasts_bp

from app.accuracy.storage import (
    get_latest_completed_run
)

from app.accuracy.comparison import get_comparison


@forecasts_bp.get("/comparison")
def forecast_comparison():

    sku_id = request.args.get("sku_id")
    store_id = request.args.get("store_id")
    run_id = request.args.get("run_id")

    if not sku_id or not store_id:
        abort(
            400,
            description="SKU ID and store ID are required"
        )

    if db.session.get(SKU, sku_id) is None:
        abort(404, description="Unknown SKU")

    if db.session.get(Store, store_id) is None:
        abort(404, description="Unknown store")

    if run_id:
        run = db.session.get(ForecastRun, run_id)
    else:
        run = get_latest_completed_run()

    if run is None or run.status != "completed":
        abort(
            404,
            description="Completed forecast run not found"
        )

    comparison = get_comparison(
        run.run_id,
        sku_id,
        store_id
    )

    historical = [
        row.to_dict()
        for row in comparison
    ]

    forecasts = Forecast.query.filter_by(
        run_id=run.run_id,
        sku_id=sku_id,
        store_id=store_id
    ).options(
        defer(Forecast.explanation)
    ).order_by(
        Forecast.week_start,
        Forecast.model
    ).all()

    future = [
        {
            "week_start": row.week_start.isoformat(),
            "forecast_units": float(row.units),
            "model": row.model,
            "provisional": row.provisional
        }
        for row in forecasts
    ]

    total_actual = sum(
        row["actual_units"]
        for row in historical
    )

    total_error = sum(
        row["absolute_error"]
        for row in historical
    )

    wape = (
        round(total_error / total_actual * 100, 2)
        if total_actual > 0
        else None
    )

    return jsonify({
        "run_id": run.run_id,
        "sku_id": sku_id,
        "store_id": store_id,
        "evaluation_available": bool(historical),
        "historical": historical,
        "future": future,
        "summary": {
            "evaluated_weeks": len(historical),
            "forecast_weeks": len(future),
            "wape": wape,
            "total_forecast_units": round(
                sum(
                    row["forecast_units"]
                    for row in future
                ),
                2
            )
        }
    }), 200