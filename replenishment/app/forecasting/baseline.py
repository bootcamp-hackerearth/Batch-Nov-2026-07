from datetime import timedelta

from app.models.sales_weekly import SalesWeekly


def get_historical_sales(sku_id, store_id, target_week):
    """Fetch historical weekly sales for a SKU and store."""

    start_date = target_week - timedelta(weeks=56)

    sales_records = (
        SalesWeekly.query
        .filter(
            SalesWeekly.sku_id == sku_id,
            SalesWeekly.store_id == store_id,
            SalesWeekly.week_start >= start_date,
            SalesWeekly.week_start < target_week
        )
        .order_by(SalesWeekly.week_start)
        .all()
    )

    return sales_records

def calculate_level_ratio(sales_records, target_week):
    """Calculate the recent sales level ratio."""

    recent_total = 0
    previous_year_total = 0

    for record in sales_records:

        weeks_difference = (
            target_week - record.week_start
        ).days // 7

        if 1 <= weeks_difference <= 4:
            recent_total += record.units

        elif 53 <= weeks_difference <= 56:
            previous_year_total += record.units

    if previous_year_total == 0:
        return 1.0

    ratio = recent_total / previous_year_total

    return ratio

def calculate_baseline_forecast(sales_records, target_week):
    """Calculate seasonal naive baseline forecast."""

    level_ratio = calculate_level_ratio(
        sales_records, target_week
    )

    previous_year_week = target_week - timedelta(weeks=52)

    previous_year_units = 0

    for record in sales_records:
        if record.week_start == previous_year_week:
            previous_year_units = record.units
            break

    forecast = previous_year_units * level_ratio

    return forecast