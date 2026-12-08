
import math


def calculate_reorder_decision(
    forecast_units_8w,
    sigma_daily,
    lead_time_days,
    moq,
    case_pack,
    unit_cost,
    on_hand,
    on_order
):
    if case_pack <= 0:
        raise ValueError("Case pack must be greater than zero.")
    if not 1 <= lead_time_days <= 60:
        raise ValueError("Lead time must be between 1 and 60 days.")
    if forecast_units_8w < 0:
        raise ValueError("Forecast units cannot be negative.")
    if sigma_daily < 0:
        raise ValueError("Daily demand standard deviation cannot be negative.")
    if moq < 0:
        raise ValueError("Minimum order quantity cannot be negative.")
    if on_hand < 0:
        raise ValueError("Current stock cannot be negative.")
    if on_order < 0:
        raise ValueError("Outstanding order quantity cannot be negative.")
    if unit_cost < 0:
        raise ValueError("Unit cost cannot be negative.")
    daily_demand = forecast_units_8w / 56

    safety_stock = (
        1.65 * sigma_daily * math.sqrt(lead_time_days)
    )

    reorder_point = (
        daily_demand * lead_time_days + safety_stock
    )

    stock_position = on_hand + on_order

    if stock_position >= reorder_point:
        return None

    raw_order = forecast_units_8w + safety_stock - stock_position

    order_qty = max(
        moq,
        math.ceil(raw_order / case_pack) * case_pack
    )

    order_value = order_qty * unit_cost

    status = (
        "auto_approved"
        if order_value <= 50000
        else "pending"
    )

    return {
        "order_qty": order_qty,
        "order_value": order_value,
        "status": status
    }
