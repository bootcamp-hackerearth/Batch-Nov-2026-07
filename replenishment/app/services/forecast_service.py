"""Services for managing forecast runs."""

import json
import logging
import os
from pathlib import Path
from sqlalchemy import select, func

from app.db.models import (
    ForecastRun,
    Forecast,
    Sku,
    Store,
    SalesWeekly,
    Holiday,
    Promotion,
)
from app.extensions import database
from app.features.features import WEEK
from app.models import lgbm
from app.models.baseline import baseline_forecast
from app.services.accuracy_service import calculate_wape
from app.services.recommendation_service import generate_recommendations

logger = logging.getLogger(__name__)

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

def latest_sales_week():
    return database.session.execute(select(func.max(SalesWeekly.week_start))).scalar_one()


def generate_provisional_forecasts(run: ForecastRun) -> None:
    """F-09: products with under 8 weeks of history get 80% of the category average."""
    latest = latest_sales_week()
    if latest is None:
        return
    cutoff = latest - 8 * WEEK

    combinations = database.session.execute(
        select(SalesWeekly.sku_id, SalesWeekly.store_id, func.max(SalesWeekly.week_start))
        .group_by(SalesWeekly.sku_id, SalesWeekly.store_id)
    ).all()

    for sku_id, store_id, last_sale in combinations:
        if last_sale <= cutoff or not has_insufficient_history(sku_id, store_id):
            continue
        sku = database.session.get(Sku, sku_id)
        units = float(get_category_average(sku.category)) * 0.8
        # same 8 weeks as every other product
        database.session.add_all([
            Forecast(run_id=run.run_id, sku_id=sku_id, store_id=store_id,
                     week_start=latest + step * WEEK, model="baseline",
                     units=units, provisional=True)
            for step in range(1, run.horizon_weeks + 1)
        ])

    database.session.commit()


def add_rows(run, key, forecast, model, is_holdout=False):
    database.session.add_all([
        Forecast(run_id=run.run_id, sku_id=key[0], store_id=key[1], week_start=week,
                 model=model, units=units, is_holdout=is_holdout)
        for week, units in forecast.items()
    ])


def generate_model_forecasts(run: ForecastRun) -> dict:
    """Compare baseline and LightGBM per category on the last 8 weeks (F-05, R-07)."""
    series = {}
    for row in database.session.execute(select(SalesWeekly)).scalars():
        series.setdefault((row.sku_id, row.store_id), {})[row.week_start] = row.units
    uplifts = {}
    if not series:
        return uplifts
    latest = latest_sales_week()
    cutoff = latest - 8 * WEEK
    holidays = database.session.execute(select(Holiday.holiday_date)).scalars().all()
    promotions = {}
    for p in database.session.execute(select(Promotion)).scalars():
        promotions.setdefault(p.sku_id, []).append((p.start_date, p.end_date))

    categories = {}
    for key, weeks in series.items():
        # R-08: nothing for products with no sales in the last 8 weeks
        if len(weeks) >= 8 and max(weeks) > cutoff:
            category = database.session.get(Sku, key[0]).category
            categories.setdefault(category, {})[key] = weeks

    for category, group in categories.items():
        name = f"lgbm_{category}"
        training = {k: {w: u for w, u in v.items() if w <= cutoff}
                    for k, v in group.items()}
        training = {k: v for k, v in training.items() if len(v) >= 8}

        base = {k: baseline_forecast(v, cutoff, 8) for k, v in training.items()}
        for key, forecast in base.items():
            add_rows(run, key, forecast, "baseline", True)

        accepted = False
        test_model = lgbm.train(training, promotions, holidays, cutoff)
        if test_model is not None:
            actuals, baseline_values, model_values = [], [], []
            for key, weeks in training.items():
                forecast = lgbm.predict(test_model, weeks, promotions.get(key[0], ()),
                                        holidays, cutoff, 8)
                add_rows(run, key, forecast, name, True)
                for week, units in forecast.items():
                    actuals.append(group[key].get(week, 0))
                    baseline_values.append(base[key][week])
                    model_values.append(units)
            baseline_wape = calculate_wape(actuals, baseline_values)
            model_wape = calculate_wape(actuals, model_values)
            accepted = model_wape is not None and model_wape < baseline_wape
            logger.info("run %s category %s: baseline WAPE %s, model WAPE %s, using %s",
                        run.run_id, category, baseline_wape, model_wape,
                        name if accepted else "baseline")
        else:
            logger.info("run %s category %s: too little data, using baseline",
                        run.run_id, category)

        # retrain on everything before forecasting the future
        final = lgbm.train(group, promotions, holidays, latest) if accepted else None
        if final is not None:
            lgbm.save(final, run.run_id, category, latest)
        for key, weeks in group.items():
            if final is not None:
                forecast = lgbm.predict(final, weeks, promotions.get(key[0], ()),
                                        holidays, latest, run.horizon_weeks)
                add_rows(run, key, forecast, name)
                # uplift = forecast with the promotion calendar minus without it
                plain = lgbm.predict(final, weeks, (), holidays, latest, run.horizon_weeks)
                uplifts[key] = sum(forecast[w] - plain[w] for w in list(forecast)[:8])
            else:
                add_rows(run, key, baseline_forecast(weeks, latest, run.horizon_weeks),
                         "baseline")


    return uplifts


def uplift_file(run_id: str) -> Path:
    return Path(os.getenv("MODEL_DIR", "models_store")) / run_id / "uplifts.json"


def load_uplifts(run_id: str) -> dict:
    path = uplift_file(run_id)
    if not path.exists():
        return {}
    return {(sku, store): value for sku, store, value in json.loads(path.read_text())}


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
        uplifts = generate_model_forecasts(run)
        generate_provisional_forecasts(run)
        uplift_file(run_id).parent.mkdir(parents=True, exist_ok=True)
        uplift_file(run_id).write_text(json.dumps([[*k, v] for k, v in uplifts.items()]))
        generate_recommendations(run, uplifts)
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
    query = select(Forecast).where(
        Forecast.run_id == latest_run_id, Forecast.is_holdout.is_(False)
    )

    if sku_id:
        query = query.where(Forecast.sku_id == sku_id)

    if store_id:
        query = query.where(Forecast.store_id == store_id)

    forecasts = database.session.execute(query).scalars().all()

    return forecasts