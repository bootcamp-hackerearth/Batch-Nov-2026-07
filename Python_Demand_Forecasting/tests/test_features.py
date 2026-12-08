from datetime import date, timedelta
from app.features import build_features

def test_build_features():

    weekly_data = [
        {
            "sku_id": "P101",
            "store_id": "S001",
            "week_start": date(2026, 11, 2),
            "units": 100,
            "net_sales": 6500.0
        },
        {
            "sku_id": "P101",
            "store_id": "S001",
            "week_start": date(2026, 11, 9),
            "units": 120,
            "net_sales": 7800.0
        },
        {
            "sku_id": "P101",
            "store_id": "S001",
            "week_start": date(2026, 11, 16),
            "units": 110,
            "net_sales": 7150.0
        },
        {
            "sku_id": "P101",
            "store_id": "S001",
            "week_start": date(2026, 11, 23),
            "units": 130,
            "net_sales": 8450.0
        },
        {
            "sku_id": "P101",
            "store_id": "S001",
            "week_start": date(2026, 11, 30),
            "units": 140,
            "net_sales": 9100.0
        }
    ]

    result = build_features(weekly_data)

    week_5 = result[4]

    assert week_5["lag_1w"] == 130
    assert week_5["lag_4w"] == 100
    assert week_5["rolling_mean_4w"] == 115
    assert week_5["week_of_year"] == 49

def test_lag_52w():

    weekly_data = []

    start_date = date(2025, 1, 6)

    for i in range(53):
        weekly_data.append({
            "sku_id": "P101",
            "store_id": "S001",
            "week_start": start_date + timedelta(weeks=i),
            "units": 100 + i,
            "net_sales": 1000.0
        })

    result = build_features(weekly_data)

    # 53rd week's lag_52w should be the first week's demand
    assert result[52]["lag_52w"] == 100
    
def test_missing_lags_are_zero():

    weekly_data = [{
        "sku_id": "P101",
        "store_id": "S001",
        "week_start": date(2026, 11, 2),
        "units": 100,
        "net_sales": 1000.0
    }]

    result = build_features(weekly_data)

    assert result[0]["lag_1w"] == 0
    assert result[0]["lag_4w"] == 0
    assert result[0]["lag_52w"] == 0
    

def test_promo_and_holiday_flags():

    weekly_data = [
        {
            "sku_id": "P101",
            "store_id": "S001",
            "week_start": date(2026, 10, 5),
            "units": 100,
            "net_sales": 1000.0
        },
        {
            "sku_id": "P102",
            "store_id": "S001",
            "week_start": date(2026, 10, 12),
            "units": 120,
            "net_sales": 1200.0
        },
        {
            "sku_id": "P103",
            "store_id": "S002",
            "week_start": date(2026, 10, 19),
            "units": 150,
            "net_sales": 1500.0
        }
    ]

    promotions = [
        {
            "sku_id": "P101",
            "store_id": "S001",
            "start_date": "2026-10-05",
            "end_date": "2026-10-07"
        },
        {
            "sku_id": "P102",
            "store_id": "S001",
            "start_date": "2026-10-12",
            "end_date": "2026-10-13"
        },
        {
            "sku_id": "P103",
            "store_id": "S002",
            "start_date": "2026-10-19",
            "end_date": "2026-10-22"
        }
    ]

    holidays = [
        {
            "holiday_name": "Sample Holiday 1",
            "holiday_date": "2026-10-02"
        },
        {
            "holiday_name": "Sample Holiday 2",
            "holiday_date": "2026-10-20"
        }
    ]

    result = build_features(
        weekly_data,
        promotions,
        holidays
    )

    assert result[0]["promo_flag"] == 1
    assert result[1]["promo_flag"] == 0
    assert result[2]["promo_flag"] == 1

    assert result[0]["holiday_flag"] == 0
    assert result[2]["holiday_flag"] == 1
