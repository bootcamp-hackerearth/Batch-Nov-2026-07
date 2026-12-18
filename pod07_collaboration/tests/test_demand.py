import math
import pytest

from replenishment_rules.demand import (
    calculate_daily_demand,
    calculate_sigma_daily,
    calculate_safety_stock,
)


def test_calculate_daily_demand():
    assert calculate_daily_demand(560) == 10


def test_daily_demand_with_zero_forecast():
    assert calculate_daily_demand(0) == 0


def test_daily_demand_rejects_negative_forecast():
    with pytest.raises(ValueError):
        calculate_daily_demand(-100)


def test_calculate_sigma_daily():
    result = calculate_sigma_daily([10, 20, 30])
    assert result == pytest.approx(math.sqrt(200 / 3))


def test_sigma_daily_rejects_empty_data():
    with pytest.raises(ValueError):
        calculate_sigma_daily([])


def test_sigma_daily_rejects_negative_sales():
    with pytest.raises(ValueError):
        calculate_sigma_daily([10, -5, 20])


def test_calculate_safety_stock():
    result = calculate_safety_stock(10, 4)
    assert result == pytest.approx(33)


def test_safety_stock_rejects_invalid_inputs():
    with pytest.raises(ValueError):
        calculate_safety_stock(-1, 4)

    with pytest.raises(ValueError):
        calculate_safety_stock(10, 0)