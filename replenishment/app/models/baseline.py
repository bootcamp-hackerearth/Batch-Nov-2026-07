#F-03 Seasonal naive baseline, TDD section 15
from datetime import date, timedelta
from typing import Mapping, Optional, Dict
from app import config
from app.domain.validators import to_week_start

def _weeks_back(week: date, n: int) -> date:
    return week - timedelta(weeks=n)

def level_ratio(weekly_units: Mapping[date, float], as_of: date) -> float:
    """(units in weeks as_of-4..as_of-1) / (units in weeks as_of-56..as_of-53).
    Missing weeks count as 0. If the denominator is 0, the ratio is 1.0."""

    recent = sum(weekly_units.get(_weeks_back(as_of, k), 0) for k in range(1, 5))
    year_ago = sum(weekly_units.get(_weeks_back(as_of, k), 0) for k in range(53, 57))
    if year_ago == 0:
        return 1.0
    return recent / year_ago

def seasonal_naive(weekly_units: Mapping[date, float], target_week, as_of: Optional[date] = None) -> float:
    #Forecast for target_week = units[target_week - 52 weeks] x level ratio.

    #weekly_units maps a Monday (week_start) to the units sold that week.
    #as_of is the first week with no actuals (the forecast origin). It defaults
    #to target_week, which is the TDD formula. For holdout or horizon forecasts
    #pass as_of so the ratio only uses weeks that are already known.

    target_week = to_week_start(target_week, "target_week")
    as_of = target_week if as_of is None else to_week_start(as_of, "as_of")
    if as_of > target_week:
        raise ValueError("as_of cannot be after target_week")
    ratio = level_ratio(weekly_units, as_of)
    return weekly_units.get(_weeks_back(target_week, 52), 0) * ratio

#F-03 as an object: holds the weekly history of one SKU-store.
class SeasonalNaiveBaseline:
    name = "baseline"  # matches forecast.model in the data model

    def __init__(self, weekly_units: Mapping[date, float]):
        self._units = dict(weekly_units)

    @classmethod
    def from_import(cls, result, sku_id: str, store_id: str) -> "SeasonalNaiveBaseline":
        #Build from an ImportResult (F-01) for one SKU-store
        series = {
            week: totals[0]
            for (sku, store, week), totals in result.weekly.items()
            if sku == sku_id and store == store_id
        }
        return cls(series)

    def forecast_week(self, target_week, as_of: Optional[date] = None) -> float:
        return seasonal_naive(self._units, target_week, as_of)

    def forecast_horizon(self, first_week, horizon_weeks: int = config.FORECAST_HORIZON_WEEKS) -> Dict[date, float]:
        #Forecast horizon_weeks weeks from first_week (the first week without actuals).
        first_week = to_week_start(first_week, "first_week")
        weeks = [first_week + timedelta(weeks=i) for i in range(horizon_weeks)]
        return {w: self.forecast_week(w, as_of=first_week) for w in weeks}