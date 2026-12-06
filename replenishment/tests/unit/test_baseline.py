"""F-03: seasonal naive baseline."""
from datetime import date, timedelta

import pytest

from app.models.baseline import SeasonalNaiveBaseline, level_ratio, seasonal_naive

T = date(2026, 12, 7)


def wk(n):
    return T - timedelta(weeks=n)


@pytest.fixture
def history():
    data = {wk(k): 10 for k in range(53, 57)}            # year-ago four weeks: 40
    data.update({wk(k): 15 for k in range(1, 5)})        # last four weeks: 60
    data[wk(52)] = 20
    data[wk(51)] = 40
    return data


def test_level_ratio(history):
    assert level_ratio(history, T) == 1.5


def test_level_ratio_falls_back_to_one():
    assert level_ratio({wk(1): 15}, T) == 1.0            # denominator 0


def test_seasonal_naive_hand_calculation(history):
    assert seasonal_naive(history, T) == 30.0            # 20 x 1.5


def test_seasonal_naive_edge_cases(history):
    assert seasonal_naive({wk(52): 20, wk(1): 15}, T) == 20.0
    assert seasonal_naive({}, T) == 0
    assert seasonal_naive(history, T + timedelta(weeks=1), as_of=T) == 60.0       # 40 x 1.5 using the origin
    with pytest.raises(ValueError, match="as_of"):
        seasonal_naive(history, T, as_of=T + timedelta(weeks=1))
    with pytest.raises(ValueError, match="Monday"):
        seasonal_naive(history, date(2026, 12, 8))


def test_baseline_class(history):
    base = SeasonalNaiveBaseline(history)
    assert base.name == "baseline" and base.forecast_week(T) == 30.0
    assert base.forecast_horizon(T, horizon_weeks=2) == {T: 30.0, T + timedelta(weeks=1): 60.0}
    assert len(base.forecast_horizon(T)) == 8


def test_baseline_from_import(sales_import):
    base = SeasonalNaiveBaseline.from_import(sales_import, "SKU001", "ST01")
    assert base.forecast_week(date(2026, 12, 7)) >= 0
