
import math


def calculate_raw_quantity(
    forecast_units_8w: float,
    safety_stock: float,
    inventory_position: int
) -> float:
    """
    Calculate the raw replenishment quantity.

    Formula:
    Forecast + Safety Stock - Inventory Position
    """
    return forecast_units_8w + safety_stock - inventory_position


def calculate_order_quantity(
    raw_quantity: float,
    moq: int,
    case_pack: int
) -> int:
    """
    Apply MOQ and round the order quantity
    up to the nearest case pack multiple.
    """
    if raw_quantity < 0:
        raise ValueError("Raw quantity cannot be negative")

    if moq < 0:
        raise ValueError("MOQ cannot be negative")

    if case_pack <= 0:
        raise ValueError("Case pack must be greater than zero")

    required_quantity = max(raw_quantity, moq)

    if required_quantity == 0:
        return 0

    return math.ceil(required_quantity / case_pack) * case_pack
