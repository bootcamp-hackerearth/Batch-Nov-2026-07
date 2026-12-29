"""Services for managing forecast runs."""

from datetime import timedelta
from sqlalchemy import select, func

from app.db.models import (
    ForecastRun,
    Forecast,
    Sku,
    Store,
    SalesWeekly,
)
from app.extensions import database

def has_insufficient_history(sku_id: str, store_id: str) -> bool:
    """Check whether a SKU-store combination has fewer than 8 weeks of history."""

    history_count = database.session.execute(
        select(func.count(SalesWeekly.week_start)).where(
            SalesWeekly.sku_id == sku_id,
            SalesWeekly.store_id == store_id,
        )
    ).scalar_one()

    return history_count < 8

def get_category_average(category: str):
    """Calculate average weekly sales for a product category."""

    category_average = database.session.execute(
        select(func.avg(SalesWeekly.units))
        .join(Sku, Sku.sku_id == SalesWeekly.sku_id)
        .where(Sku.category == category)
    ).scalar_one()

    return category_average or 0

def generate_provisional_forecasts(run: ForecastRun) -> None:
    """Generate provisional forecasts for SKU-store combinations with less than 8 weeks of history."""

    combinations = database.session.execute(
        select(
            SalesWeekly.sku_id,
            SalesWeekly.store_id,
        ).distinct()
    ).all()

    for sku_id, store_id in combinations:

        if not has_insufficient_history(sku_id, store_id):
            continue

        sku = database.session.get(Sku, sku_id)
        category_average = get_category_average(sku.category)

        forecast_units = float(category_average) * 0.8

        latest_week = database.session.execute(
            select(func.max(SalesWeekly.week_start)).where(
                SalesWeekly.sku_id == sku_id,
                SalesWeekly.store_id == store_id,
            )
        ).scalar_one()

        for week in range(1, run.horizon_weeks + 1):

            forecast = Forecast(
                run_id=run.run_id,
                sku_id=sku_id,
                store_id=store_id,
                week_start=latest_week + timedelta(weeks=week),
                model="baseline",
                units=forecast_units,
                provisional=True,
            )

            database.session.add(forecast)

    database.session.commit()

def start_forecast_run(horizon_weeks: int) -> ForecastRun | None:
    """Create a forecast run if no other run is in progress."""

    active_run = database.session.execute(
        select(ForecastRun).where(
            ForecastRun.status.in_(["queued", "running"])
        )
    ).scalar_one_or_none()

    if active_run:
        return None

    run = ForecastRun(horizon_weeks=horizon_weeks)

    database.session.add(run)
    database.session.commit()

    run_id = run.run_id
    try:
        generate_provisional_forecasts(run)
        run.status = "completed"
        database.session.commit()
    except Exception:
        database.session.rollback()
        database.session.get(ForecastRun, run_id).status = "failed"
        database.session.commit()
        raise
    
    return run

def get_forecasts(sku_id: str | None = None, store_id: str | None = None):
    """Retrieve forecasts with optional SKU and store filters."""

    if sku_id and not database.session.get(Sku, sku_id):
        return None

    if store_id and not database.session.get(Store, store_id):
        return None

    latest_run_id = (
        select(ForecastRun.run_id)
        .where(ForecastRun.status == "completed")
        .order_by(ForecastRun.created_at.desc())
        .limit(1)
        .scalar_subquery()
    )
    query = select(Forecast).where(Forecast.run_id == latest_run_id)

    if sku_id:
        query = query.where(Forecast.sku_id == sku_id)

    if store_id:
        query = query.where(Forecast.store_id == store_id)

    forecasts = database.session.execute(query).scalars().all()

    return forecasts