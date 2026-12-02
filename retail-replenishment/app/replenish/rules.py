
from datetime import datetime
from math import ceil, sqrt

from app.models.sku import SKU
from app.models.replenishment_rec import ReplenishmentRec


def recommend_replenishment(
    sku: SKU,
    store_id: str,
    forecast_units_8w: float,
    sigma_daily: float,
    on_hand: int,
    on_order: int,
    rec_id: str,
    created_at: datetime,
    service_level_z: float = 1.65,
    approval_threshold_inr: float = 50000,
) -> ReplenishmentRec | None:
    """
    Generate a replenishment recommendation for one SKU-store pair.

    Returns:
        ReplenishmentRec if additional stock is required.
        None if the current inventory is sufficient.
    """

    if not isinstance(sku, SKU):
        raise TypeError("sku must be a SKU object")

    if not store_id.strip():
        raise ValueError("Store ID cannot be empty")

    if not rec_id.strip():
        raise ValueError("Recommendation ID cannot be empty")

    if not isinstance(created_at, datetime):
        raise TypeError("created_at must be a datetime")

    if forecast_units_8w < 0:
        raise ValueError("Forecast cannot be negative")

    if sigma_daily < 0:
        raise ValueError("Daily standard deviation cannot be negative")

    if on_hand < 0 or on_order < 0:
        raise ValueError("Inventory quantities cannot be negative")

    if service_level_z <= 0:
        raise ValueError("Service level Z must be positive")

    if approval_threshold_inr < 0:
        raise ValueError("Approval threshold cannot be negative")
    
    daily_demand = forecast_units_8w / 56

    safety_stock = (
        service_level_z
        * sigma_daily
        * sqrt(sku.lead_time_days)
    )

    reorder_point = (
        daily_demand * sku.lead_time_days
        + safety_stock
    )

    inventory_position = on_hand + on_order

    if inventory_position >= reorder_point:
        return None

    raw_order_qty = (
        forecast_units_8w
        + safety_stock
        - inventory_position
    )

    order_qty = max(
        sku.moq,
        ceil(raw_order_qty / sku.case_pack) * sku.case_pack
    )

    order_value = order_qty * sku.unit_cost

    if order_value <= approval_threshold_inr:
        status = "auto_approved"
    else:
        status = "pending"

    drivers = [
        f"Forecast next 8 weeks: {forecast_units_8w:.0f} units",
        (
            f"Safety stock for {sku.lead_time_days}-day lead time: "
            f"{safety_stock:.0f} units"
        ),
        (
            f"Inventory position: {inventory_position} units "
            f"(on hand: {on_hand}, on order: {on_order})"
        ),
    ]

    return ReplenishmentRec(
        rec_id=rec_id,
        sku_id=sku.sku_id,
        store_id=store_id,
        created_at=created_at,
        reorder_point=reorder_point,
        safety_stock=safety_stock,
        order_qty=order_qty,
        order_value=order_value,
        status=status,
        drivers=drivers,
    )
