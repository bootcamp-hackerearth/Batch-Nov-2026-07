from replenishment.app.models.baseline import (
    calculate_level_ratio,
    seasonal_naive_forecast
)


def test_calculate_level_ratio():
    result = calculate_level_ratio(500, 400)
    assert result == 1.25


def test_zero_denominator():
    result = calculate_level_ratio(500, 0)
    assert result == 1.0


def test_seasonal_naive_forecast():
    result = seasonal_naive_forecast(100, 1.25)
    assert result == 125.0