from datetime import timedelta

from sqlalchemy import func

from app.extensions import db
from app.db_models import (
    SKU,
    SalesWeekly,
    Forecast,
    ForecastRun
)

from app.forecasting.provisional import (
    is_provisional,
    calculate_provisional_demand
)


def generate_forecasts(run):

    sales_groups = db.session.query(
        SalesWeekly.sku_id,
        SalesWeekly.store_id
    ).distinct().all()

    records_created = 0

    for sku_id, store_id in sales_groups:

        sku = db.session.get(SKU, sku_id)

        history = SalesWeekly.query.filter_by(
            sku_id=sku_id,
            store_id=store_id
        ).order_by(
            SalesWeekly.week_start
        ).all()

        if not history:
            continue

        history_weeks = len(history)

        provisional = is_provisional(history_weeks)

        if provisional:

            category_average = db.session.query(
                func.avg(SalesWeekly.units)
            ).join(
                SKU,
                SalesWeekly.sku_id == SKU.sku_id
            ).filter(
                SKU.category == sku.category,
                SalesWeekly.store_id == store_id
            ).scalar()

            weekly_demand = calculate_provisional_demand(
                float(category_average)
            )

        else:

            recent_history = history[-4:]

            weekly_demand = round(
                sum(record.units for record in recent_history)
                / len(recent_history),
                2
            )

        last_week = history[-1].week_start

        for week in range(1, run.horizon_weeks + 1):

            forecast_week = last_week + timedelta(
                weeks=week
            )

            forecast = Forecast(
                run_id=run.run_id,
                sku_id=sku_id,
                store_id=store_id,
                week_start=forecast_week,
                model="baseline",
                units=weekly_demand,
                provisional=provisional
            )

            db.session.add(forecast)

            records_created += 1

    return records_created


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
            raise ValueError("No sales history available")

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