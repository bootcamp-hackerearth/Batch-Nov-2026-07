"""F-04, F-09 and the forecast run: LightGBM per category, new products, runner, accuracy report."""
import uuid
from datetime import date, timedelta
from decimal import Decimal

import joblib
import pytest

from app.accuracy.report import build_report
from app.features.features import FEATURE_COLUMNS, FeatureBuilder
from app.models.lgbm import LightGBMForecaster, forecast_horizon, training_data
from app.models.new_product import (
    CATEGORY_AVERAGE_MODEL, category_averages, forecast_new_products, provisional_series, weeks_of_history,
)
from app.models.runner import run_forecast, run_forecast_all, to_forecast_rows

T = date(2026, 12, 7)
LAST = date(2026, 11, 30)


def small_training_set():
    weekly = {("S1", "ST1", T - timedelta(weeks=k)): 10 + k for k in range(1, 25)}
    builder = FeatureBuilder(weekly)
    rows = [builder.build("S1", "ST1", T - timedelta(weeks=k)) for k in range(1, 12)]
    return weekly, rows, [weekly[("S1", "ST1", r.week_start)] for r in rows]


# ---------------------------------------------------------------- LightGBMForecaster
def test_forecaster_lifecycle_and_read_only_properties(tmp_path):
    _, rows, targets = small_training_set()
    model = LightGBMForecaster("Beverages")
    assert not model.is_trained and model.name == "lgbm_Beverages" and model.feature_list == FEATURE_COLUMNS
    with pytest.raises(RuntimeError):
        model.predict(rows)
    with pytest.raises(RuntimeError):
        model.save(tmp_path)
    assert model.train(rows, targets, trained_on=date(2026, 12, 3)) is model
    assert model.is_trained and model.trained_on == date(2026, 12, 3) and model.n_rows == len(rows)
    with pytest.raises(AttributeError):
        model.category = "Other"                                              # type: ignore[misc]
    assert model.predict([]) == [] and all(p >= 0 for p in model.predict(rows))


@pytest.mark.parametrize("rows_n, targets_n", [(0, 0), (3, 2)])
def test_training_needs_matching_rows_and_targets(rows_n, targets_n):
    _, rows, targets = small_training_set()
    with pytest.raises(ValueError):
        LightGBMForecaster("C").train(rows[:rows_n], targets[:targets_n])


def test_save_and_load_round_trip(tmp_path):
    _, rows, targets = small_training_set()
    model = LightGBMForecaster("Beverages").train(rows, targets, trained_on=date(2026, 12, 3))
    path = model.save(tmp_path / "models")
    assert path.name == "lgbm_Beverages.joblib"
    loaded = LightGBMForecaster.load(path)
    assert loaded.trained_on == date(2026, 12, 3) and loaded.category == "Beverages"
    assert loaded.n_rows == len(rows) and loaded.predict(rows) == model.predict(rows)


def test_load_rejects_a_different_feature_list(tmp_path):
    _, rows, targets = small_training_set()
    path = LightGBMForecaster("C").train(rows, targets).save(tmp_path)
    bundle = joblib.load(path)
    bundle["feature_list"] = ["something_else"]
    joblib.dump(bundle, path)
    with pytest.raises(ValueError, match="feature list"):
        LightGBMForecaster.load(path)


def test_training_data_window_and_warmup():
    weekly = {("S1", "ST1", LAST - timedelta(weeks=k)): 5 for k in range(30)}
    builder = FeatureBuilder(weekly)
    rows, targets = training_data(builder, weekly, [("S1", "ST1")], LAST)
    assert len(rows) == 26 and len(targets) == 26                       # 30 weeks minus 4 warm-up weeks
    short, _ = training_data(builder, weekly, [("S1", "ST1")], LAST, train_weeks=10)
    assert len(short) == 10
    none, _ = training_data(builder, weekly, [("NOPE", "ST1")], LAST)
    assert none == []


def test_forecast_horizon_feeds_predictions_back():
    weekly, rows, targets = small_training_set()
    model = LightGBMForecaster("C").train(rows, targets)
    out = forecast_horizon(model, weekly, [("S1", "ST1")], T, 4)
    assert sorted(out) == [("S1", "ST1", T + timedelta(weeks=i)) for i in range(4)]
    assert all(v >= 0 for v in out.values())


# ---------------------------------------------------------------- F-09 new products
def series(sku, n_weeks, units, store="ST1"):
    return {(sku, store, LAST - timedelta(weeks=k)): units for k in range(n_weeks)}


def test_new_product_forecast_by_hand():
    data = {**series("Z", 8, 10), **series("Y", 8, 30), **series("X", 7, 999)}
    cats = {"Z": "Cat", "Y": "Cat", "X": "Cat"}
    assert weeks_of_history(data) == {("Z", "ST1"): 8, ("Y", "ST1"): 8, ("X", "ST1"): 7}
    assert category_averages(data, cats) == {"Cat": 20.0}                # X is not used for its own average
    fc = forecast_new_products(data, cats)
    assert len(fc) == 8 and set(fc.values()) == {(16.0, CATEGORY_AVERAGE_MODEL)}      # 20 x 0.8
    assert min(w for (_s, _st, w) in fc) == LAST + timedelta(weeks=1)
    assert max(w for (_s, _st, w) in fc) == LAST + timedelta(weeks=8)
    assert provisional_series(fc) == {("X", "ST1")}


def test_new_product_without_category_history_gets_nothing():
    assert forecast_new_products(series("N", 3, 50), {"N": "Orphan"}) == {}


def test_t07_on_the_sample_data(forecasts, weekly_units):
    rows = to_forecast_rows(uuid.uuid4(), forecasts)
    bev = [u for (sku, _st, _w), u in weekly_units.items() if sku in ("SKU001", "SKU002", "SKU003")]
    expected = Decimal(str(sum(bev) / len(bev) * 0.8)).quantize(Decimal("0.01"))
    new = [r for r in rows if r.sku_id == "SKU009" and r.store_id == "ST01"]
    assert len(new) == 8 and all(r.provisional and r.model == "category_average" for r in new)
    assert all(r.units == expected for r in new)
    assert not any(r.provisional for r in rows if r.sku_id == "SKU001")


# ---------------------------------------------------------------- runner
def test_run_forecast_baseline_only(weekly_units, sku_category, promotions, holidays, baseline_only):
    fc = run_forecast(weekly_units, sku_category, promotions, holidays, baseline_only)
    assert len(fc) == 24 * 8 and {m for _u, m in fc.values()} == {"baseline"}
    assert min(w for (_s, _st, w) in fc) == LAST + timedelta(weeks=1)
    assert not any(s in ("SKU009", "SKU010") for (s, _st, _w) in fc)          # new products are F-09


def test_run_forecast_all_adds_provisional_rows(forecasts):
    assert len(forecasts) == 240
    models = {m for _u, m in forecasts.values()}
    assert models == {"lgbm_Beverages", "lgbm_Dairy", "lgbm_Snacks", "category_average"}
    assert all(units >= 0 for units, _m in forecasts.values())


@pytest.mark.slow
def test_run_forecast_saves_models(weekly_units, sku_category, promotions, holidays, accepted, tmp_path):
    run_forecast(weekly_units, sku_category, promotions, holidays, accepted, model_dir=tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "lgbm_Beverages.joblib", "lgbm_Dairy.joblib", "lgbm_Snacks.joblib"]


def test_to_forecast_rows_converts_units_to_decimal(forecasts):
    rows = to_forecast_rows(uuid.uuid4(), forecasts)
    assert len(rows) == 240 and sum(r.provisional for r in rows) == 48
    assert all(isinstance(r.units, Decimal) for r in rows)


# ---------------------------------------------------------------- accuracy report (F-05)
def test_build_report_on_the_sample_data(accuracy_report):
    assert set(accuracy_report) == {"Beverages", "Dairy", "Snacks"}
    assert {c: r["series"] for c, r in accuracy_report.items()} == {"Beverages": 9, "Dairy": 6, "Snacks": 9}
    for result in accuracy_report.values():
        assert set(result) == {"baseline_wape", "model_wape", "accepted", "series"}
        assert result["accepted"] == (result["model_wape"] < result["baseline_wape"])


def test_dairy_baseline_wape_by_hand(accuracy_report, weekly_units):
    first = LAST - timedelta(weeks=59)
    actual, forecast = [], []
    for sku in ("SKU007", "SKU008"):
        for store in ("ST01", "ST02", "ST03"):
            for h in range(8):
                actual.append(weekly_units.get((sku, store, first + timedelta(weeks=52 + h)), 0))
                forecast.append(weekly_units.get((sku, store, first + timedelta(weeks=h)), 0))
    expected = round(sum(abs(a - f) for a, f in zip(actual, forecast)) / sum(actual) * 100, 1)
    assert accuracy_report["Dairy"]["baseline_wape"] == expected


@pytest.mark.slow
def test_report_is_repeatable_and_can_save_models(weekly_units, sku_category, promotions, holidays,
                                                  accuracy_report, tmp_path):
    again = build_report(weekly_units, sku_category, promotions, holidays, model_dir=tmp_path)
    assert again == accuracy_report and len(list(tmp_path.iterdir())) == 3
