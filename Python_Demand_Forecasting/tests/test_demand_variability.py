
from datetime import date, timedelta

from app.demand_variability import calculate_sigma_daily


def test_sigma_daily_with_56_days():
    start_date = date(2026, 1, 1)

    sales = [
        {
            "sku_id": "P101",
            "store_id": "S001",
            "sale_date": start_date + timedelta(days=i),
            "units": 10 if i % 2 == 0 else 20,
            "net_sales": 0.0
        }
        for i in range(56)
    ]

    result = calculate_sigma_daily(sales)

    assert ("P101", "S001") in result
    assert result[("P101", "S001")] > 0


def test_missing_sales_dates_are_counted_as_zero():
    start_date = date(2026, 1, 1)

    sales = [
        {
            "sku_id": "P101",
            "store_id": "S001",
            "sale_date": start_date,
            "units": 10,
            "net_sales": 0.0
        },
        {
            "sku_id": "P101",
            "store_id": "S001",
            "sale_date": start_date + timedelta(days=2),
            "units": 20,
            "net_sales": 0.0
        }
    ]

    result = calculate_sigma_daily(sales)

    assert result[("P101", "S001")] > 0
