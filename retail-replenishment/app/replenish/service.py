from app.extensions import db
from app.db_models.sku import SKU
from app.db_models.sales_weekly import SalesWeekly
from app.db_models.inventory_position import InventoryPosition
from app.db_models.replenishment_rec import ReplenishmentRec
from app.replenish.rules import (
    calculate_safety_stock,
    calculate_reorder_point,
    calculate_inventory_position,
    calculate_order_quantity,
    calculate_order_value,
)


def create_recommendation(sku_id, store_id, service_level_z, approval_threshold):
    sku = db.session.get(SKU, sku_id)
    if sku is None:
        raise LookupError("Unknown SKU")

    inventory = InventoryPosition.query.filter_by(sku_id=sku_id, store_id=store_id).first()
    if inventory is None:
        raise LookupError("Inventory position not found for SKU and store")

    rows = (
        SalesWeekly.query.filter_by(sku_id=sku_id, store_id=store_id)
        .order_by(SalesWeekly.week_start.asc())
        .all()
    )
    if not rows:
        raise ValueError("Sales history is required to calculate replenishment")

    weekly_demands = [float(row.units) for row in rows]
    daily_demands = [units / 7.0 for units in weekly_demands]
    average_daily_demand = sum(daily_demands) / len(daily_demands)

    safety_stock = calculate_safety_stock(
        daily_demands, sku.lead_time_days, service_level_z
    )
    reorder_point = calculate_reorder_point(
        average_daily_demand, sku.lead_time_days, safety_stock
    )
    inventory_position = calculate_inventory_position(
        inventory.on_hand, inventory.on_order, inventory.reserved
    )
    order_qty = calculate_order_quantity(
        reorder_point, inventory_position, sku.case_pack, sku.moq
    )
    order_value = calculate_order_value(order_qty, float(sku.unit_cost))

    status = "auto_approved" if order_value <= approval_threshold else "pending"

    recommendation = ReplenishmentRec(
        sku_id=sku_id,
        store_id=store_id,
        reorder_point=round(reorder_point, 2),
        safety_stock=round(safety_stock, 2),
        order_qty=order_qty,
        order_value=order_value,
        status=status,
        drivers={
            "average_daily_demand": round(average_daily_demand, 4),
            "lead_time_days": sku.lead_time_days,
            "inventory_position": inventory_position,
            "case_pack": sku.case_pack,
            "moq": sku.moq,
            "service_level_z": service_level_z,
        },
    )
    db.session.add(recommendation)
    db.session.commit()
    return recommendation
