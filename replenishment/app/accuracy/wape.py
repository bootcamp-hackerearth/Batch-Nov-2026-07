import math
from app.models import SalesWeekly, SKU
from app.forecasting.baseline import (
    get_historical_sales,
    calculate_baseline_forecast
)



def calculate_wape(actual_values, forecast_values):
    """Calculate Weighted Absolute Percentage Error."""

    if len(actual_values) != len(forecast_values):
        raise ValueError("Actual and forecast lengths must match")

    if not actual_values:
        raise ValueError("Sales data cannot be empty")

    for value in [*actual_values, *forecast_values]:
        if not math.isfinite(value) or value < 0:
            raise ValueError(
                "Sales and forecast values must be finite and non-negative"
            )

    total_error = sum(
        abs(actual - forecast)
        for actual, forecast in zip(actual_values, forecast_values)
    )

    total_actual = sum(actual_values)

    if total_actual == 0:
        raise ValueError(
            "WAPE cannot be calculated when total actual sales is zero"
        )

    return round((total_error / total_actual) * 100, 1)



def evaluate_baseline_wape(category):
    """Evaluate baseline forecasts using the latest 8 sales weeks."""

    # Get the latest 8 distinct sales weeks
    holdout_weeks = (
        SalesWeekly.query
        .with_entities(SalesWeekly.week_start)
        .distinct()
        .order_by(SalesWeekly.week_start.desc())
        .limit(8)
        .all()
    )

    holdout_weeks = [row[0] for row in holdout_weeks]

    if len(holdout_weeks) < 8:
        raise ValueError("Eight weeks of sales data are required")

    actual_values = []
    forecast_values = []

    # Get all SKUs in the requested category
    skus = SKU.query.filter_by(category=category).all()

    if not skus:
        raise ValueError("Category not found")

    sku_ids = [sku.sku_id for sku in skus]

    # Get actual sales for the holdout period
    actual_records = (
        SalesWeekly.query
        .filter(
            SalesWeekly.sku_id.in_(sku_ids),
            SalesWeekly.week_start.in_(holdout_weeks)
        )
        .all()
    )

    # Generate a historical prediction for each actual record
    for actual in actual_records:

        historical_sales = get_historical_sales(
            actual.sku_id,
            actual.store_id,
            actual.week_start
        )

        predicted_units = calculate_baseline_forecast(
            historical_sales,
            actual.week_start
        )

        actual_values.append(float(actual.units))
        forecast_values.append(float(predicted_units))

    if not actual_values:
        raise ValueError("No actual sales found for this category")

    return {
        "category": category,
        "holdout_weeks": len(holdout_weeks),
        "records_evaluated": len(actual_values),
        "baseline_wape": calculate_wape(
            actual_values,
            forecast_values
        )
    }
