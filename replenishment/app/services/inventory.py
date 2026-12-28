import math

from app.accuracy.wape import calculate_wape as compute_wape


def validate_non_negative(name, value):
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite non-negative number")


def calculate_safety_stock(sigma_daily, lead_time_days, service_level_z=1.65):
    validate_non_negative("sigma_daily", sigma_daily)
    validate_non_negative("service_level_z", service_level_z)

    if not math.isfinite(lead_time_days) or not 1 <= lead_time_days <= 60:
        raise ValueError("Lead time must be between 1 and 60 days")

    safety_stock = (
        service_level_z
        * sigma_daily
        * math.sqrt(lead_time_days)
    )

    return round(safety_stock, 2)


def calculate_order_quantity(raw_quantity, case_pack, moq=0):
    validate_non_negative("raw_quantity", raw_quantity)
    validate_non_negative("moq", moq)

    if isinstance(case_pack, bool) or not isinstance(case_pack, int) or case_pack < 1:
        raise ValueError("Case pack must be a positive integer")

    if raw_quantity == 0:
        return 0

    required_quantity = max(raw_quantity, moq)

    return math.ceil(required_quantity / case_pack) * case_pack


def get_recommendation_status(order_value, approval_threshold=50000):
    validate_non_negative("order_value", order_value)
    validate_non_negative("approval_threshold", approval_threshold)

    if order_value <= approval_threshold:
        return "auto_approved"

    return "pending"


def calculate_wape(actuals, forecasts):
    # Preserve compatibility with existing callers
    return compute_wape(actuals, forecasts)


def calculate_provisional_forecast(
    category_average,
    history_weeks,
    minimum_history_weeks=8
):
    validate_non_negative("category_average", category_average)
    validate_non_negative("history_weeks", history_weeks)

    if minimum_history_weeks < 1:
        raise ValueError("Minimum history must be at least one week")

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
    moq=0,
    service_level_z=1.65
):
    validate_non_negative("forecast_units_next_8w", forecast_units_next_8w)
    validate_non_negative("on_hand", on_hand)
    validate_non_negative("on_order", on_order)

    # Validate supplier constraints
    calculate_order_quantity(0, case_pack, moq)

    # Calculate average daily demand
    daily_demand = forecast_units_next_8w / 56

    # Calculate safety stock
    safety_stock = calculate_safety_stock(
        sigma_daily,
        lead_time_days,
        service_level_z
    )

    # Calculate reorder point
    reorder_point = (
        daily_demand * lead_time_days
        + safety_stock
    )

    # Calculate current stock position
    stock_position = on_hand + on_order

    if stock_position >= reorder_point:
        return None

    # Calculate required order quantity
    raw_quantity = max(
        0,
        forecast_units_next_8w
        + safety_stock
        - stock_position
    )

    order_qty = calculate_order_quantity(
        raw_quantity,
        case_pack,
        moq
    )

    if order_qty == 0:
        return None

    return {
        "daily_demand": round(daily_demand, 2),
        "safety_stock": safety_stock,
        "reorder_point": round(reorder_point, 2),
        "order_qty": order_qty
    }