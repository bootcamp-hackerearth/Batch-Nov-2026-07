
from app.wape import calculate_wape


def test_calculate_wape():
    actuals = [100, 200, 300]
    forecasts = [90, 220, 280]

    result = calculate_wape(actuals, forecasts)

    assert result == 0.08333333333333333


def test_wape_with_perfect_forecast():
    actuals = [100, 200, 300]
    forecasts = [100, 200, 300]

    result = calculate_wape(actuals, forecasts)

    assert result == 0.0


def test_wape_with_zero_actuals():
    actuals = [0, 0, 0]
    forecasts = [10, 20, 30]

    result = calculate_wape(actuals, forecasts)

    assert result is None
