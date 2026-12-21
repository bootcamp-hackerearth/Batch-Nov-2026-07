import math
from statistics import pstdev


def validate_nonnegative(value, field):
    if value < 0:
        raise ValueError(f"{field} cannot be negative")


def calculate_safety_stock(daily_demands, lead_time_days, service_level_z):
    if lead_time_days < 0:
        raise ValueError("lead_time_days cannot be negative")
    if service_level_z < 0:
        raise ValueError("service_level_z cannot be negative")
    if not daily_demands:
        raise ValueError("daily_demands cannot be empty")
    if any(value < 0 for value in daily_demands):
        raise ValueError("daily demand cannot be negative")
    demand_std = pstdev(daily_demands) if len(daily_demands) > 1 else 0.0
    return service_level_z * demand_std * math.sqrt(lead_time_days)


def calculate_reorder_point(average_daily_demand, lead_time_days, safety_stock):
    for value, field in (
        (average_daily_demand, "average_daily_demand"),
        (lead_time_days, "lead_time_days"),
        (safety_stock, "safety_stock"),
    ):
        validate_nonnegative(value, field)
    return average_daily_demand * lead_time_days + safety_stock


def calculate_inventory_position(on_hand, on_order, reserved):
    for value, field in ((on_hand, "on_hand"), (on_order, "on_order"), (reserved, "reserved")):
        validate_nonnegative(value, field)
    return on_hand + on_order - reserved


def round_to_case_pack(quantity, case_pack, moq=1):
    if quantity < 0:
        raise ValueError("quantity cannot be negative")
    if case_pack <= 0 or moq <= 0:
        raise ValueError("case_pack and moq must be positive")
    if quantity == 0:
        return 0
    quantity = max(quantity, moq)
    return int(math.ceil(quantity / case_pack) * case_pack)


def calculate_order_quantity(reorder_point, inventory_position, case_pack, moq):
    validate_nonnegative(reorder_point, "reorder_point")
    raw_quantity = max(0, math.ceil(reorder_point - inventory_position))
    return round_to_case_pack(raw_quantity, case_pack, moq)


def calculate_order_value(order_qty, unit_cost):
    validate_nonnegative(order_qty, "order_qty")
    validate_nonnegative(unit_cost, "unit_cost")
    return round(order_qty * unit_cost, 2)
