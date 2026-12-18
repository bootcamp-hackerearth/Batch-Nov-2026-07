from decimal import Decimal

from . import demand
from . import inventory
from . import quantity
from . import approval


def generate_recommendation(
    sku_id: str,
    store_id: str,
    forecast_units_8w: float,
    sigma_daily: float,
    lead_time_days: int,
    on_hand: int,
    on_order: int,
    moq: int,
    case_pack: int,
    unit_cost: Decimal,
    has_valid_forecast: bool = True
) -> dict | None:
    """Generate a replenishment recommendation for one SKU-store."""

    if not isinstance(sku_id, str) or not sku_id.strip():
        raise ValueError("SKU ID cannot be empty")

    if not isinstance(store_id, str) or not store_id.strip():
        raise ValueError("Store ID cannot be empty")

    if not isinstance(has_valid_forecast, bool):
        raise ValueError("Forecast eligibility must be a boolean")

    # Exclude SKUs without valid forecast eligibility.
    if not has_valid_forecast:
        return None

    # Step 1: Calculate demand and safety stock.
    daily_demand = demand.calculate_daily_demand(
        forecast_units_8w
    )

    safety_stock = demand.calculate_safety_stock(
        sigma_daily,
        lead_time_days
    )

    # Step 2: Calculate inventory position and reorder point.
    inventory_position = inventory.calculate_inventory_position(
        on_hand,
        on_order
    )

    reorder_point = inventory.calculate_reorder_point(
        daily_demand,
        lead_time_days,
        safety_stock
    )

    # Step 3: Check whether replenishment is required.
    if not inventory.needs_replenishment(
        inventory_position,
        reorder_point,
        has_valid_forecast
    ):
        return None

    # Step 4: Calculate the recommended order quantity.
    raw_quantity = quantity.calculate_raw_quantity(
        forecast_units_8w,
        safety_stock,
        inventory_position
    )

    order_qty = quantity.calculate_order_quantity(
        raw_quantity,
        moq,
        case_pack
    )

    # Step 5: Calculate order value and approval status.
    order_value = approval.calculate_order_value(
        order_qty,
        unit_cost
    )

    status = approval.determine_approval_status(
        order_value
    )

    # Step 6: Generate recommendation explanations.
    drivers = [
        f"Forecast next 8 weeks: {forecast_units_8w:g} units",
        (
            f"Safety stock for {lead_time_days}-day lead time: "
            f"{safety_stock:.2f} units"
        ),
        f"On hand and on order: {inventory_position} units"
    ]

    # Step 7: Return the complete recommendation.
    return {
        "sku_id": sku_id,
        "store_id": store_id,
        "daily_demand": round(daily_demand, 2),
        "safety_stock": round(safety_stock, 2),
        "reorder_point": round(reorder_point, 2),
        "inventory_position": inventory_position,
        "order_qty": order_qty,
        "order_value": order_value,
        "status": status,
        "drivers": drivers
    }
