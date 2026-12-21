from datetime import timedelta
from uuid import uuid4

from app.extensions import db
from app.db_models.sku import SKU
from app.db_models.store import Store
from app.db_models.sales_weekly import SalesWeekly
from app.db_models.forecast import Forecast
from app.forecasting.baseline import moving_average_forecast


def run_forecast(horizon_weeks=8, min_history_weeks=8):
    latest = Forecast.query.order_by(Forecast.id.desc()).first()
    if latest is not None and latest.run_id == "RUNNING":
        raise RuntimeError("A forecast run is already in progress")

    run_id = str(uuid4())
    skus = SKU.query.all()
    stores = Store.query.all()
    created = 0

    for sku in skus:
        for store in stores:
            rows = (
                SalesWeekly.query.filter_by(sku_id=sku.sku_id, store_id=store.store_id)
                .order_by(SalesWeekly.week_start.asc())
                .all()
            )
            if len(rows) < min_history_weeks:
                continue
            predictions = moving_average_forecast(
                [row.units for row in rows], horizon_weeks
            )
            last_week = rows[-1].week_start
            for index, units in enumerate(predictions, start=1):
                db.session.add(Forecast(
                    run_id=run_id,
                    sku_id=sku.sku_id,
                    store_id=store.store_id,
                    week_start=last_week + timedelta(weeks=index),
                    model="moving_average",
                    units=units,
                    provisional=True,
                ))
                created += 1

    db.session.commit()
    return {"run_id": run_id, "forecast_rows": created}
