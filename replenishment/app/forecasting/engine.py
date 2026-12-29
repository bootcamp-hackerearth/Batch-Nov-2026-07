from sqlalchemy import insert

from app.extensions import db
from app.db_models import Forecast, ForecastRun

from app.forecasting.features import load_weekly_sales

from app.forecasting.lightgbm_model import (
    load_categories,
    load_calendar
)

from app.forecasting.selection import (
    generate_selected_forecasts
)

from app.accuracy.storage import save_evaluation


def generate_forecasts(run):
    history = load_weekly_sales()

    categories = load_categories()
    promotions, holidays = load_calendar()

    forecasts, evaluation = generate_selected_forecasts(
        history,
        categories,
        promotions,
        holidays,
        run.horizon_weeks
    )

    records = []

    for row in forecasts.itertuples(index=False):
        records.append({
            "run_id": run.run_id,
            "sku_id": row.sku_id,
            "store_id": row.store_id,
            "week_start": row.week_start.date(),
            "model": row.model,
            "units": float(row.units),
            "provisional": bool(row.provisional),
            "explanation": row.explanation
        })

    if records:
        db.session.execute(
            insert(Forecast),
            records
        )

    save_evaluation(
        run.run_id,
        evaluation,
        history
    )

    return len(records)


def process_queued_run():
    run = ForecastRun.query.filter_by(
        status="queued",
        active_slot=1
    ).with_for_update().first()

    if run is None:
        db.session.rollback()
        return None

    run_id = run.run_id

    try:
        run.status = "running"

        db.session.flush()

        records_created = generate_forecasts(run)

        if records_created == 0:
            raise ValueError(
                "No sales history available"
            )

        run.status = "completed"
        run.active_slot = None

        db.session.commit()

        return {
            "run_id": run_id,
            "status": "completed",
            "records_created": records_created
        }

    except Exception:
        db.session.rollback()

        failed_run = ForecastRun.query.filter_by(
            run_id=run_id,
            status="queued",
            active_slot=1
        ).with_for_update().first()

        if failed_run is not None:
            failed_run.status = "failed"
            failed_run.active_slot = None

            db.session.commit()

        else:
            db.session.rollback()

        raise