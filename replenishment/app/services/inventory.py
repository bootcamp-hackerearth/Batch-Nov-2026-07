import math


def calculate_safety_stock(sigma_daily, lead_time_days, service_level_z=1.65):

    safety_stock = (
        service_level_z
        * sigma_daily
        * math.sqrt(lead_time_days)
    )

    return round(safety_stock, 2)


def calculate_order_quantity(raw_quantity, case_pack, moq=0):
    rounded_quantity = math.ceil(raw_quantity / case_pack) * case_pack

    return max(rounded_quantity, moq)


def get_recommendation_status(order_value, approval_threshold=50000):
    if order_value <= approval_threshold:
        return "auto_approved"

    return "pending"


def calculate_wape(actuals, forecasts):
    total_error = sum(
        abs(actual - forecast)
        for actual, forecast in zip(actuals, forecasts)
    )

    total_actual = sum(actuals)

    if total_actual == 0:
        raise ValueError("Actual sales total cannot be zero")

    return round((total_error / total_actual) * 100, 1)
