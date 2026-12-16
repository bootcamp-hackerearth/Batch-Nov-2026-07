"""Services for managing forecast runs."""

from sqlalchemy import select

from app.db.models import ForecastRun
from app.extensions import database
from app.db.models import ForecastRun, Forecast, Sku, Store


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

    return run

def get_forecasts(sku_id: str | None = None, store_id: str | None = None):
    """Retrieve forecasts with optional SKU and store filters."""

    if sku_id and not database.session.get(Sku, sku_id):
        return None

    if store_id and not database.session.get(Store, store_id):
        return None

    query = select(Forecast)

    if sku_id:
        query = query.where(Forecast.sku_id == sku_id)

    if store_id:
        query = query.where(Forecast.store_id == store_id)

    forecasts = database.session.execute(query).scalars().all()

    return forecasts