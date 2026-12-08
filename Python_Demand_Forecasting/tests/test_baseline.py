from datetime import date, timedelta

from app.baseline import seasonal_naive_forecast


def test_seasonal_naive_forecast():
    weekly_data = []

    start_date = date(2025, 1, 6)

    # Create 56 weeks of sales history
    for week in range(56):
        weekly_data.append({
            "sku_id": "P101",
            "store_id": "S001",
            "week_start": start_date + timedelta(weeks=week),
            "units": 100
        })

    result = seasonal_naive_forecast(weekly_data)

    assert len(result) == 1
    assert result[0]["forecast_units"] == 100
    
def test_seasonal_naive_zero_denominator():
    weekly_data = []

    start_date = date(2025, 1, 6)

    for week in range(56):
        units = 100

        # Make the previous-year comparison period zero
        if week < 4:
            units = 0

        weekly_data.append({
            "sku_id": "P101",
            "store_id": "S001",
            "week_start": start_date + timedelta(weeks=week),
            "units": units
        })

    result = seasonal_naive_forecast(weekly_data)

    assert len(result) == 1
    assert result[0]["forecast_units"] == 100
    
def test_seasonal_naive_level_ratio():
    weekly_data = []

    start_date = date(2025, 1, 6)

    for week in range(56):
        units = 100

        # Previous-year comparison period: 50 units each
        if week < 4:
            units = 50

        # Latest four weeks: 100 units each
        if week >= 52:
            units = 100

        weekly_data.append({
            "sku_id": "P101",
            "store_id": "S001",
            "week_start": start_date + timedelta(weeks=week),
            "units": units
        })

    result = seasonal_naive_forecast(weekly_data)

    # Ratio = 400 / 200 = 2
    # Forecast = 100 * 2 = 200
    assert result[0]["forecast_units"] == 200
    
def test_separate_sku_store_forecasts():
    weekly_data = []

    start_date = date(2025, 1, 6)

    for week in range(56):
        weekly_data.append({
            "sku_id": "P101",
            "store_id": "S001",
            "week_start": start_date + timedelta(weeks=week),
            "units": 100
        })

        weekly_data.append({
            "sku_id": "P102",
            "store_id": "S002",
            "week_start": start_date + timedelta(weeks=week),
            "units": 200
        })

    result = seasonal_naive_forecast(weekly_data)

    assert len(result) == 2

    forecasts = {
        (item["sku_id"], item["store_id"]): item["forecast_units"]
        for item in result
    }

    assert forecasts[("P101", "S001")] == 100
    assert forecasts[("P102", "S002")] == 200