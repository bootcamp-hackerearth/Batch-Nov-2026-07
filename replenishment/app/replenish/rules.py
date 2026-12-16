import math

def calculate_safety_stock(sigma_daily, lead_time_days, z=1.65):

    if sigma_daily < 0:
        raise ValueError("Demand variability cannot be negative")

    if not 1 <= lead_time_days <= 60:
        raise ValueError("Lead time must be between 1 and 60 days")

    safety_stock = z * sigma_daily * math.sqrt(lead_time_days)

    return round(safety_stock, 2)


def calculate_reorder_point(
    daily_demand,
    lead_time_days,
    safety_stock
):

    if daily_demand < 0:
        raise ValueError("Daily demand cannot be negative")

    if not 1 <= lead_time_days <= 60:
        raise ValueError("Lead time must be between 1 and 60 days")

    if safety_stock < 0:
        raise ValueError("Safety stock cannot be negative")

    reorder_point = (
        daily_demand * lead_time_days
    ) + safety_stock

    return round(reorder_point, 2)

from math import ceil
from decimal import Decimal


def calculate_order_quantity(raw_order, case_pack, moq=0):
    if case_pack <= 0:
        raise ValueError("Case pack must be positive")

    if moq < 0:
        raise ValueError("MOQ cannot be negative")

    required_quantity = max(raw_order, moq, 0)

    order_quantity = ceil(
        required_quantity / case_pack
    ) * case_pack

    return order_quantity


def determine_approval_status(order_value):
    order_value = Decimal(str(order_value))

    if order_value < 0:
        raise ValueError("Order value cannot be negative")

    if order_value <= Decimal("50000.00"):
        return "auto_approved"

    return "pending"