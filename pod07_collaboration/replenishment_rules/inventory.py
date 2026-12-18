
import math


def _validate_non_negative_integer(value: int, field_name: str) -> None:
    """Validate a non-negative integer. Boolean values are not accepted."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{field_name} must be a non-negative integer")


def _validate_non_negative_number(value: float, field_name: str) -> None:
    """Validate a finite, non-negative number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be a non-negative finite number")

    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{field_name} must be a non-negative finite number")


def calculate_inventory_position(on_hand: int, on_order: int) -> int:
    """Calculate inventory position."""
    _validate_non_negative_integer(on_hand, "on_hand")
    _validate_non_negative_integer(on_order, "on_order")

    return on_hand + on_order


def calculate_reorder_point(
    daily_demand: float,
    lead_time_days: int,
    safety_stock: float,
) -> float:
    """Calculate reorder point."""
    _validate_non_negative_number(daily_demand, "daily_demand")
    _validate_non_negative_integer(lead_time_days, "lead_time_days")
    _validate_non_negative_number(safety_stock, "safety_stock")

    if not 1 <= lead_time_days <= 60:
        raise ValueError("lead_time_days must be between 1 and 60")

    return (daily_demand * lead_time_days) + safety_stock


def needs_replenishment(
    inventory_position: int,
    reorder_point: float,
    has_valid_forecast: bool = True,
    is_discontinued: bool = False,
) -> bool:
    """
    Decide whether replenishment is required.

    Replenishment is required only when:
    - SKU is not discontinued.
    - A valid forecast is available.
    - Inventory position is below reorder point.

    Equality does not trigger replenishment.
    """
    _validate_non_negative_integer(inventory_position, "inventory_position")
    _validate_non_negative_number(reorder_point, "reorder_point")

    if not isinstance(has_valid_forecast, bool):
        raise ValueError("has_valid_forecast must be a boolean")

    if not isinstance(is_discontinued, bool):
        raise ValueError("is_discontinued must be a boolean")

    return (
        not is_discontinued
        and has_valid_forecast
        and inventory_position < reorder_point
    )
