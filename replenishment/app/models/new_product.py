"""New product handling (F-09, R-04): provisional forecasts for SKU-stores with little history."""
from collections import defaultdict
from datetime import date, timedelta
from typing import Dict, Iterable, Mapping, Set, Tuple

from app import config
from app.models.lifecycle import discontinued_series

NEW_PRODUCT_FACTOR = 0.8
CATEGORY_AVERAGE_MODEL = "category_average"


def weeks_of_history(weekly_units: Mapping[Tuple[str, str, date], float]
                     ) -> Dict[Tuple[str, str], int]:
    """Number of weeks with sales for each (sku_id, store_id)."""
    counts: Dict[Tuple[str, str], int] = defaultdict(int)
    for (sku, store, _week) in weekly_units:
        counts[(sku, store)] += 1
    return dict(counts)


def category_averages(weekly_units: Mapping[Tuple[str, str, date], float],
                      sku_category: Mapping[str, str]) -> Dict[str, float]:
    """Average weekly units of one SKU at one store, per category.

    Only established SKU-stores (at least MIN_HISTORY_WEEKS weeks) are used, so a new
    product never feeds its own average.
    """
    history = weeks_of_history(weekly_units)
    totals: Dict[str, float] = defaultdict(float)
    counts: Dict[str, int] = defaultdict(int)
    for (sku, store, _week), units in weekly_units.items():
        if sku in sku_category and history[(sku, store)] >= config.MIN_HISTORY_WEEKS:
            totals[sku_category[sku]] += units
            counts[sku_category[sku]] += 1
    return {category: totals[category] / counts[category] for category in counts}


def forecast_new_products(weekly_units: Mapping[Tuple[str, str, date], float],
                          sku_category: Mapping[str, str],
                          horizon_weeks: int = config.FORECAST_HORIZON_WEEKS
                          ) -> Dict[Tuple[str, str, date], Tuple[float, str]]:
    """(sku_id, store_id, week_start) -> (units, 'category_average') for every new SKU-store.

    forecast = category average weekly units x 0.8 for each of the next horizon_weeks weeks.
    A category with no established SKU-store has no average, so its new products get no forecast.
    SKU-stores that stopped selling (R-08) get none either.
    """
    last_week = max(w for (_s, _st, w) in weekly_units)
    first_week = last_week + timedelta(weeks=1)
    averages = category_averages(weekly_units, sku_category)
    stopped = discontinued_series(weekly_units)                  # R-08: no forecast for these
    result: Dict[Tuple[str, str, date], Tuple[float, str]] = {}
    for (sku, store), n in sorted(weeks_of_history(weekly_units).items()):
        category = sku_category.get(sku)
        if n >= config.MIN_HISTORY_WEEKS or category not in averages or (sku, store) in stopped:
            continue
        units = averages[category] * NEW_PRODUCT_FACTOR
        for step in range(horizon_weeks):
            result[(sku, store, first_week + timedelta(weeks=step))] = (units, CATEGORY_AVERAGE_MODEL)
    return result


def provisional_series(forecasts: Mapping[Tuple[str, str, date], Tuple[float, str]]
                       ) -> Set[Tuple[str, str]]:
    """The (sku_id, store_id) pairs whose forecast is provisional."""
    return {(sku, store) for (sku, store, _w), (_u, model) in forecasts.items()
            if model == CATEGORY_AVERAGE_MODEL}
