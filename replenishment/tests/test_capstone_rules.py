from datetime import date, timedelta
from json import loads

import pandas as pd
from lightgbm import Booster

from app.forecasting.calendar import promotion_flag
from app.forecasting.lightgbm_model import calendar_flags, build_prediction_features
from app.forecasting.selection import generate_selected_forecasts
from app.forecasting.seasonal_naive import seasonal_naive_forecast
from app.forecasting.features import FEATURE_COLUMNS
from app.scheduling.jobs import build_scheduler, replenishment_job

MONDAY = date(2026, 12, 21)


def test_three_distinct_promotion_days():
    two = [(MONDAY, MONDAY + timedelta(days=1))] * 2
    assert promotion_flag(MONDAY, two) == 0
    assert promotion_flag(MONDAY, two + [(MONDAY + timedelta(days=2), MONDAY + timedelta(days=2))]) == 1


def test_future_flags():
    p = [("P001", "S001", MONDAY, MONDAY + timedelta(days=1))]
    assert calendar_flags("P001", "S001", MONDAY, p, {MONDAY}) == (0, 1)


def test_missing_prediction_lags():
    result = build_prediction_features({}, pd.Timestamp(MONDAY), "P001", "S001", [], set())
    assert result["lag_1"] == result["lag_52"] == result["rolling_mean_4"] == 0


def history(sku, count, end="2026-12-21"):
    return pd.DataFrame({
        "sku_id": sku, "store_id": "S001",
        "week_start": pd.date_range(end=end, periods=count, freq="W-MON"),
        "units": 100, "promo_flag": 0, "holiday_flag": 0
    })


def test_discontinued_series():
    data = pd.concat([history("P001", 12), history("P002", 12, "2026-10-26")])
    forecasts, _ = generate_selected_forecasts(data, {"P001": "Grocery", "P002": "Grocery"}, [], set())
    assert set(forecasts["sku_id"]) == {"P001"}


def test_recent_gap_uses_common_horizon():
    data = pd.concat([history("P001", 12), history("P002", 12, "2026-12-14")])
    result, _ = generate_selected_forecasts(data, {"P001": "Grocery", "P002": "Grocery"}, [], set())
    assert len(result) == 16
    assert result.groupby("sku_id")["week_start"].min().nunique() == 1


def test_baseline_ratio_fallback():
    data = history("P001", 52)
    assert seasonal_naive_forecast(data).iloc[0]["units"] == 100


def test_persisted_models(tmp_path):
    out = tmp_path / "run"
    forecasts, result = generate_selected_forecasts(
        history("P001", 65), {"P001": "Grocery"}, [], set(), model_directory=out
    )
    manifest = loads((out / "manifest.json").read_text())
    assert manifest["features"] == FEATURE_COLUMNS
    assert manifest["training_weeks"] == 104
    assert manifest["models"][0]["category"] == "Grocery"
    assert Booster(model_file=str(out / manifest["models"][0]["file"])).feature_name() == FEATURE_COLUMNS


def test_scheduler_import_gate(app, monkeypatch):
    def unexpected():
        raise AssertionError("No replenishment without fresh imported sales")
    monkeypatch.setattr("app.scheduling.jobs.generate_recommendations", unexpected)
    assert replenishment_job(app, require_fresh_sales=True) is None
    assert build_scheduler(app).get_job("daily_replenishment").args[1] is True
