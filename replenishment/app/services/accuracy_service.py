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
            func.coalesce(SalesWeekly.units, 0),
            Forecast.units,
        )
        .join(Sku, Sku.sku_id == Forecast.sku_id)
        .outerjoin(
            SalesWeekly,
            (SalesWeekly.sku_id == Forecast.sku_id)
            & (SalesWeekly.store_id == Forecast.store_id)
            & (SalesWeekly.week_start == Forecast.week_start),
        )
        .where(Forecast.run_id == latest_run.run_id, Forecast.is_holdout.is_(True))
    )

    if category:
        query = query.where(Sku.category == category)

    pairs = {}
    for name, model, actual, forecast in database.session.execute(query):
        actuals, forecasts = pairs.setdefault(name, {}).setdefault(model, ([], []))
        actuals.append(float(actual))
        forecasts.append(float(forecast))

    report = {
        name: {model: calculate_wape(*values) for model, values in models.items()}
        for name, models in pairs.items()
    }

    results = []

    for category_name, models in report.items():
        baseline_wape = models.get("baseline")

        model_wapes = {
            name: value
            for name, value in models.items()
            if name.startswith("lgbm_")
        }

        for model_name, model_wape in (model_wapes or {None: None}).items():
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


def get_holdout_series(category: str) -> list:
    run_id = database.session.execute(
        select(ForecastRun.run_id).where(ForecastRun.status == "completed")
        .order_by(ForecastRun.created_at.desc()).limit(1)
    ).scalar_one_or_none()
    rows = database.session.execute(
        select(Forecast.week_start, Forecast.model, Forecast.units,
               func.coalesce(SalesWeekly.units, 0))
        .join(Sku, Sku.sku_id == Forecast.sku_id)
        .outerjoin(SalesWeekly,
                   (SalesWeekly.sku_id == Forecast.sku_id)
                   & (SalesWeekly.store_id == Forecast.store_id)
                   & (SalesWeekly.week_start == Forecast.week_start))
        .where(Forecast.run_id == run_id, Forecast.is_holdout.is_(True),
               Sku.category == category)
    )
    weeks = {}
    for week, model, units, actual in rows:
        total = weeks.setdefault(week, {"actual": 0, "baseline": 0, "model": None})
        if model == "baseline":
            total["baseline"] += float(units)
            total["actual"] += float(actual)
        else:
            total["model"] = (total["model"] or 0) + float(units)
    return [{"week_start": w.isoformat(), **weeks[w]} for w in sorted(weeks)]
