from collections import defaultdict
from datetime import timedelta
from app.importer import import_sales_history, aggregate_weekly

def seasonal_naive_forecast(weekly_data):
    """
    Generate seasonal naive forecasts for each SKU-store.
    """

    grouped_data = defaultdict(list)

    # Group weekly records by SKU and store
    for record in weekly_data:
        key = (record["sku_id"], record["store_id"])
        grouped_data[key].append(record)

    forecasts = []

    for (sku_id, store_id), records in grouped_data.items():

        records.sort(key=lambda item: item["week_start"])

        # We need 56 weeks of history
        if len(records) < 56:
            continue

        # Target is the week after the latest available week
        latest_week = records[-1]["week_start"]
        target_week = latest_week + timedelta(weeks=1)

        # Latest 4 weeks: t-4 to t-1
        recent_units = sum(
            record["units"] for record in records[-4:]
        )

        # Same 4 weeks from previous year: t-56 to t-53
        previous_year_units = sum(
            record["units"] for record in records[-56:-52]
        )

        # Calculate level ratio
        if previous_year_units == 0:
            ratio = 1.0
        else:
            ratio = recent_units / previous_year_units

        # Seasonal naive forecast
        forecast_units = records[-52]["units"] * ratio

        forecasts.append({
            "sku_id": sku_id,
            "store_id": store_id,
            "target_week": target_week,
            "forecast_units": forecast_units
        })

    return forecasts


def seasonal_naive_forecast_8w(weekly_data):
    """
    Generate an eight-week seasonal naive forecast
    for each SKU-store combination.
    """

    grouped_data = defaultdict(list)

    for record in weekly_data:
        key = (record["sku_id"], record["store_id"])
        grouped_data[key].append(record)

    forecasts = []

    for (sku_id, store_id), records in grouped_data.items():

        records.sort(key=lambda item: item["week_start"])

        if len(records) < 56:
            continue

        latest_week = records[-1]["week_start"]

        recent_units = sum(
            record["units"] for record in records[-4:]
        )

        previous_year_units = sum(
            record["units"] for record in records[-56:-52]
        )

        if previous_year_units == 0:
            ratio = 1.0
        else:
            ratio = recent_units / previous_year_units

        # Generate forecasts for the next eight weeks
        for week_number in range(1, 9):

            seasonal_record = records[-52 + week_number - 1]

            forecast_units = seasonal_record["units"] * ratio

            forecasts.append({
                "sku_id": sku_id,
                "store_id": store_id,
                "target_week": latest_week + timedelta(weeks=week_number),
                "forecast_units": forecast_units
            })

    return forecasts


def generate_baseline_forecasts():
    sales, rejected_rows = import_sales_history("data/sales.csv")
    weekly_data = aggregate_weekly(sales)

    forecasts = seasonal_naive_forecast(weekly_data)

    return forecasts, rejected_rows