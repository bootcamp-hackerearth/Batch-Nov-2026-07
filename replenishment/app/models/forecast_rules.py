"""Checks for the data and forecast rules R-04 to R-08. Each raises its own exception."""
from collections import defaultdict
from datetime import date, timedelta
from typing import Dict, List, Mapping, Sequence, Set, Tuple

from app.domain.forecast import Forecast
from app.models.new_product import CATEGORY_AVERAGE_MODEL, weeks_of_history
from app.replenish.rule_checks import (
    R04_MIN_HISTORY_WEEKS, R06_HORIZON_WEEKS, DiscontinuedSkuViolation, HorizonRuleViolation,
    ModelChoiceViolation, NegativeUnitsViolation, ProvisionalRuleViolation,
)


def verify_no_negative_units(units_by_day: Mapping[Tuple[str, str, date], float]) -> None:
    """R-05: sales used for forecasting never contain negative units (returns have their own feed).

    Pass the daily units: a weekly total could hide a negative row behind positive sales.
    """
    for (sku, store, day), units in sorted(units_by_day.items()):
        if units < 0:
            raise NegativeUnitsViolation(
                f"{sku}/{store} on {day}: {units} units; negative units belong in the returns feed")


def verify_provisional_flags(weekly_units: Mapping[Tuple[str, str, date], float],
                             rows: Sequence[Forecast]) -> None:
    """R-04: provisional exactly when a SKU-store has fewer than 8 weeks of history."""
    history = weeks_of_history(weekly_units)
    for row in rows:
        weeks = history.get((row.sku_id, row.store_id), 0)
        must_be_provisional = weeks < R04_MIN_HISTORY_WEEKS
        if row.provisional != must_be_provisional:
            raise ProvisionalRuleViolation(
                f"{row.sku_id}/{row.store_id} has {weeks} weeks of history, so provisional "
                f"must be {must_be_provisional}, got {row.provisional}")
        if row.provisional != (row.model == CATEGORY_AVERAGE_MODEL):
            raise ProvisionalRuleViolation(
                f"{row.sku_id}/{row.store_id}: provisional rows use model '{CATEGORY_AVERAGE_MODEL}' "
                f"(got '{row.model}', provisional={row.provisional})")


def verify_horizon(rows: Sequence[Forecast], horizon_weeks: int = R06_HORIZON_WEEKS) -> None:
    """R-06: every SKU-store is forecast for exactly 8 consecutive weeks."""
    weeks_by_series: Dict[Tuple[str, str], List[date]] = defaultdict(list)
    for row in rows:
        weeks_by_series[(row.sku_id, row.store_id)].append(row.week_start)
    for (sku, store), weeks in sorted(weeks_by_series.items()):
        weeks.sort()
        if len(weeks) != horizon_weeks:
            raise HorizonRuleViolation(f"{sku}/{store} has {len(weeks)} forecast weeks, not {horizon_weeks}")
        if any(b - a != timedelta(weeks=1) for a, b in zip(weeks, weeks[1:])):
            raise HorizonRuleViolation(f"{sku}/{store} forecast weeks are not consecutive")


def verify_model_choice(accuracy: Mapping[str, dict],
                        forecasts: Mapping[Tuple[str, str, date], Tuple[float, str]],
                        sku_category: Mapping[str, str]) -> None:
    """R-07: LightGBM only where its holdout WAPE beat the baseline; baseline everywhere else."""
    checked: Set[Tuple[str, str]] = set()
    for (sku, _store, _week), (_units, model) in forecasts.items():
        category = sku_category.get(sku, "")
        if model == CATEGORY_AVERAGE_MODEL or (category, model) in checked:
            continue
        checked.add((category, model))
        result = accuracy.get(category)
        if model.startswith("lgbm_"):
            if model != f"lgbm_{category}":
                raise ModelChoiceViolation(f"{sku} is in {category} but was forecast by {model}")
            if (result is None or not result["accepted"] or result["model_wape"] is None
                    or result["baseline_wape"] is None
                    or result["model_wape"] > result["baseline_wape"]):
                raise ModelChoiceViolation(
                    f"{category}: {model} used but its holdout WAPE did not beat the baseline ({result})")
        elif result is not None and result["accepted"]:
            raise ModelChoiceViolation(
                f"{category}: the model beat the baseline ({result}) but the baseline was used")


def verify_has_forecast(sku_id: str, store_id: str, forecast_series: Set[Tuple[str, str]]) -> None:
    """R-08: a recommendation needs a forecast row; stopped SKU-stores have none."""
    if (sku_id, store_id) not in forecast_series:
        raise DiscontinuedSkuViolation(
            f"{sku_id}/{store_id} has no forecast (discontinued), so no recommendation is allowed")
