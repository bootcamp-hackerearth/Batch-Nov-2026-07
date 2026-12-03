import pytest

from forecast import (
    calculate_average,
    create_adjustment,
    BasicForecast,
    AdjustedForecast
)


# Reusable sample sales data
@pytest.fixture
def sample_sales():
    return [10, 12, 8, 15, 10, 14, 15]


def test_calculate_average(sample_sales):
    assert calculate_average(sample_sales) == 12.0


def test_empty_sales():
    assert calculate_average([]) == 0.0


def test_basic_forecast(sample_sales):
    forecast = BasicForecast(sample_sales)

    assert forecast.predict() == 12.0


def test_adjustment_closure():
    adjust = create_adjustment(0.25)

    assert adjust(12) == 15.0


@pytest.mark.parametrize(
    "factor, expected",
    [
        (0.0, 12.0),
        (0.25, 15.0),
        (0.15, 13.8),
        (0.20, 14.4),
        (0.10, 13.2)
    ]
)
def test_adjusted_forecast(sample_sales, factor, expected):

    forecast = AdjustedForecast(sample_sales, factor)

    assert forecast.predict() == pytest.approx(expected)