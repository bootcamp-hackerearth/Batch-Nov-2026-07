"""Services for calculating forecast accuracy."""

from sqlalchemy import func, select

from app.db.models import Forecast, ForecastRun, SalesWeekly, Sku
from app.extensions import database


def calculate_wape(actuals, forecasts) -> float | None:
    """WAPE as a percentage, or None when actual demand is zero."""
    total = sum(actuals)
    if total == 0:
        return None
    return float(sum(abs(a - f) for a, f in zip(actuals, forecasts)) / total * 100)


def _one_decimal(value):
    return None if value is None else round(value, 1)


def get_accuracy(category: str | None = None):
    """Calculate WAPE for each forecast model by category."""

    latest_run = database.session.execute(
        select(ForecastRun)
        .where(ForecastRun.status == "completed")
        .order_by(ForecastRun.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    if latest_run is None:
        return None

    query = (
        select(
            Sku.category,
            Forecast.model,
            func.sum(
                func.abs(SalesWeekly.units - Forecast.units)
            ).label("absolute_error"),
            func.sum(SalesWeekly.units).label("total_actual"),
        )
        .join(Sku, Sku.sku_id == Forecast.sku_id)
        .join(
            SalesWeekly,
            (
                (SalesWeekly.sku_id == Forecast.sku_id)
                & (SalesWeekly.store_id == Forecast.store_id)
                & (SalesWeekly.week_start == Forecast.week_start)
            ),
        )
        .where(Forecast.run_id == latest_run.run_id)
        .group_by(Sku.category, Forecast.model)
    )

    if category:
        query = query.where(Sku.category == category)

    rows = database.session.execute(query).all()

    report = {}

    for row in rows:
        if row.category not in report:
            report[row.category] = {}

        if row.total_actual == 0:
            wape = None
        else:
            wape = float(row.absolute_error / row.total_actual * 100)

        report[row.category][row.model] = wape

    results = []

    for category_name, models in report.items():
        baseline_wape = models.get("baseline")

        model_wapes = {
            name: value
            for name, value in models.items()
            if name.startswith("lgbm_")
        }

        for model_name, model_wape in model_wapes.items():
            accepted = (
                baseline_wape is not None
                and model_wape is not None
                and model_wape < baseline_wape
            )

            results.append({
                "category": category_name,
                "baseline_wape": _one_decimal(baseline_wape),
                "model": model_name,
                "model_wape": _one_decimal(model_wape),
                "accepted": accepted,
            })

    if not category:
        return results

    # TDD section 14: one object for the requested category
    found = results[0] if results else {
        "baseline_wape": _one_decimal(report.get(category, {}).get("baseline")),
        "model_wape": None,
        "accepted": False,
    }
    return {k: found[k] for k in ("baseline_wape", "model_wape", "accepted")}
