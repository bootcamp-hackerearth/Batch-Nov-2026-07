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


def calculate_provisional_forecast(
    category_average,
    history_weeks,
    minimum_history_weeks=8
):
    if history_weeks < minimum_history_weeks:
        forecast = category_average * 0.8
        return round(forecast, 2), True

    return round(category_average, 2), False

def calculate_replenishment(
    forecast_units_next_8w,
    sigma_daily,
    lead_time_days,
    on_hand,
    on_order,
    case_pack,
    moq=0
):
    # Calculate average daily demand
    daily_demand = forecast_units_next_8w / 56

    # Calculate safety stock
    safety_stock = calculate_safety_stock(
        sigma_daily,
        lead_time_days
    )

    # Calculate reorder point
    reorder_point = (
        daily_demand * lead_time_days
        + safety_stock
    )

    # Calculate current stock position
    stock_position = on_hand + on_order

    # Check whether replenishment is required
    if stock_position >= reorder_point:
        return None

    # Calculate required order quantity
    raw_quantity = (
        forecast_units_next_8w
        + safety_stock
        - stock_position
    )

    order_qty = calculate_order_quantity(
        raw_quantity,
        case_pack,
        moq
    )

    return {
        "daily_demand": round(daily_demand, 2),
        "safety_stock": safety_stock,
        "reorder_point": round(reorder_point, 2),
        "order_qty": order_qty
    }