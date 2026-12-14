from datetime import date

from app.forecasting.baseline import (
    calculate_level_ratio,
    calculate_baseline_forecast
)


class MockSalesRecord:

    def __init__(self, week_start, units):
        self.week_start = week_start
        self.units = units


def test_calculate_level_ratio():

    target_week = date(2026, 12, 28)

    sales_records = [
        MockSalesRecord(date(2026, 12, 21), 20),
        MockSalesRecord(date(2026, 12, 14), 15),
        MockSalesRecord(date(2026, 12, 7), 10),
        MockSalesRecord(date(2026, 11, 30), 5),

        MockSalesRecord(date(2025, 12, 22), 10),
        MockSalesRecord(date(2025, 12, 15), 10),
        MockSalesRecord(date(2025, 12, 8), 10),
        MockSalesRecord(date(2025, 12, 1), 10),
    ]

    ratio = calculate_level_ratio(
        sales_records, target_week
    )

    assert ratio == 1.25


def test_zero_previous_year_sales():

    target_week = date(2026, 12, 28)

    sales_records = [
        MockSalesRecord(date(2026, 12, 21), 20),
        MockSalesRecord(date(2026, 12, 14), 15),
        MockSalesRecord(date(2026, 12, 7), 10),
        MockSalesRecord(date(2026, 11, 30), 5),
    ]

    ratio = calculate_level_ratio(
        sales_records, target_week
    )

    assert ratio == 1.0


def test_calculate_baseline_forecast():

    target_week = date(2026, 12, 28)

    sales_records = [
        MockSalesRecord(date(2026, 12, 21), 20),
        MockSalesRecord(date(2026, 12, 14), 15),
        MockSalesRecord(date(2026, 12, 7), 10),
        MockSalesRecord(date(2026, 11, 30), 5),

        MockSalesRecord(date(2025, 12, 22), 10),
        MockSalesRecord(date(2025, 12, 15), 10),
        MockSalesRecord(date(2025, 12, 8), 10),
        MockSalesRecord(date(2025, 12, 1), 10),

        MockSalesRecord(date(2025, 12, 29), 40),
    ]

    forecast = calculate_baseline_forecast(
        sales_records, target_week
    )

    assert forecast == 50.0


def test_missing_base_week_returns_zero_forecast():

    target_week = date(2026, 12, 28)

    sales_records = [
        MockSalesRecord(date(2026, 12, 21), 20),
        MockSalesRecord(date(2026, 12, 14), 15),
        MockSalesRecord(date(2026, 12, 7), 10),
        MockSalesRecord(date(2026, 11, 30), 5),

        MockSalesRecord(date(2025, 12, 22), 10),
        MockSalesRecord(date(2025, 12, 15), 10),
        MockSalesRecord(date(2025, 12, 8), 10),
        MockSalesRecord(date(2025, 12, 1), 10),
    ]

    forecast = calculate_baseline_forecast(
        sales_records, target_week
    )

    assert forecast == 0.0