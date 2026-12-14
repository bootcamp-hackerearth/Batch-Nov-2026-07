
import pytest

from app.accuracy.wape import calculate_wape


def test_calculate_wape():
    actual = [100, 200, 100]
    forecast = [90, 180, 110]

    result = calculate_wape(actual, forecast)

    assert result == 10.0


def test_wape_with_zero_error():
    actual = [100, 200]
    forecast = [100, 200]

    result = calculate_wape(actual, forecast)

    assert result == 0.0


def test_wape_with_zero_actual_sales():
    actual = [0, 0]
    forecast = [10, 20]

    with pytest.raises(ValueError):
        calculate_wape(actual, forecast)
