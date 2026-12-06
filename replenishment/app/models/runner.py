"""Forecast run: next-horizon forecasts using the model R-07 allows for each category."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, Iterable, List, Mapping, Tuple

from app import config
from app.domain.forecast import Forecast
from app.features.features import FeatureBuilder
from app.models.baseline import SeasonalNaiveBaseline
from app.models.lgbm import LightGBMForecaster, forecast_horizon, training_data
from app.models.lifecycle import discontinued_series
from app.models.new_product import CATEGORY_AVERAGE_MODEL, forecast_new_products


def run_forecast(weekly_units: Mapping[Tuple[str, str, date], float],
                 sku_category: Mapping[str, str], promotions: Iterable,
                 holidays: Iterable, accepted: Mapping[str, bool],
                 horizon_weeks: int = config.FORECAST_HORIZON_WEEKS,
                 model_dir=None) -> Dict[Tuple[str, str, date], Tuple[float, str]]:
    """(sku_id, store_id, week_start) -> (forecast units, model name).

    A category uses its LightGBM model only if accepted[category] is True (R-07),
    otherwise the seasonal naive baseline. SKU-stores with fewer than
    MIN_HISTORY_WEEKS weeks are skipped here (new products are F-09).
    """
    promotions, holidays = tuple(promotions), frozenset(holidays)
    last_week = max(w for (_s, _st, w) in weekly_units)
    first_week = last_week + timedelta(weeks=1)

    stopped = discontinued_series(weekly_units)          # R-08: no forecast, so no recommendation
    weeks_of_history: Dict[Tuple[str, str], int] = defaultdict(int)
    for (sku, store, _w) in weekly_units:
        weeks_of_history[(sku, store)] += 1
    by_category = defaultdict(list)
    for (sku, store), n in sorted(weeks_of_history.items()):
        if n >= config.MIN_HISTORY_WEEKS and sku in sku_category and (sku, store) not in stopped:
            by_category[sku_category[sku]].append((sku, store))

    builder = FeatureBuilder(weekly_units, promotions, holidays)
    result: Dict[Tuple[str, str, date], Tuple[float, str]] = {}
    for category, sku_stores in sorted(by_category.items()):
        if accepted.get(category, False):
            rows, targets = training_data(builder, weekly_units, sku_stores, last_week)
            model = LightGBMForecaster(category).train(rows, targets, trained_on=date.today())
            if model_dir is not None:
                model.save(model_dir)
            forecasts = forecast_horizon(model, weekly_units, sku_stores, first_week,
                                         horizon_weeks, promotions, holidays)
            model_name = model.name
        else:
            forecasts = {}
            for sku, store in sku_stores:
                series = {w: v for (s, st, w), v in weekly_units.items() if s == sku and st == store}
                base = SeasonalNaiveBaseline(series).forecast_horizon(first_week, horizon_weeks)
                forecasts.update({(sku, store, w): u for w, u in base.items()})
            model_name = SeasonalNaiveBaseline.name
        for key, units in forecasts.items():
            result[key] = (units, model_name)
    return result


def run_forecast_all(weekly_units, sku_category, promotions, holidays, accepted,
                     horizon_weeks: int = config.FORECAST_HORIZON_WEEKS, model_dir=None):
    """run_forecast for established SKU-stores plus provisional forecasts for new ones (F-09)."""
    forecasts = run_forecast(weekly_units, sku_category, promotions, holidays, accepted,
                             horizon_weeks, model_dir)
    forecasts.update(forecast_new_products(weekly_units, sku_category, horizon_weeks))
    return forecasts


def to_forecast_rows(run_id, forecasts: Mapping[Tuple[str, str, date], Tuple[float, str]]
                     ) -> List[Forecast]:
    """Turn forecast results into forecast table rows; provisional for category_average (F-09)."""
    return [
        Forecast(run_id, sku, store, week, model, Decimal(str(units)),
                 provisional=(model == CATEGORY_AVERAGE_MODEL))
        for (sku, store, week), (units, model) in sorted(forecasts.items())
    ]
