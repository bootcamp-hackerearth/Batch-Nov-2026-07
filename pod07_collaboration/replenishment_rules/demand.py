import math
from statistics import pstdev

from .config import FORECAST_HORIZON_DAYS, SERVICE_LEVEL_Z


def calculate_daily_demand(forecast_units_8w: float) -> float:
    """Calculate average daily demand from an 8-week forecast."""
    if forecast_units_8w < 0:
        raise ValueError("Forecast units cannot be negative.")

    return forecast_units_8w / FORECAST_HORIZON_DAYS


def calculate_sigma_daily(daily_sales: list[float]) -> float:
    """Calculate population standard deviation of daily sales."""
    if not daily_sales:
        raise ValueError("Daily sales data cannot be empty.")

    if any(sales < 0 for sales in daily_sales):
        raise ValueError("Daily sales cannot be negative.")

    return pstdev(daily_sales)


def calculate_safety_stock(
    sigma_daily: float,
    lead_time_days: int
) -> float:
    """Calculate safety stock using demand variability and lead time."""
    if sigma_daily < 0:
        raise ValueError("Daily demand standard deviation cannot be negative.")

    if lead_time_days <= 0:
        raise ValueError("Lead time must be greater than zero.")

    return SERVICE_LEVEL_Z * sigma_daily * math.sqrt(lead_time_days)