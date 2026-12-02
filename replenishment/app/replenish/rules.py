
import math

from app.config import SERVICE_LEVEL_Z, APPROVAL_THRESHOLD_INR


# Calculates whether a product needs additional stock
def reorder_decision(
    forecast_units_8w: float,
    sigma_daily: float,
    lead_time_days: int,
    moq: int,
    case_pack: int,
    unit_cost: float,
    on_hand: int,
    on_order: int
) -> dict | None:

    daily_demand = forecast_units_8w / 56

    safety_stock = (
        SERVICE_LEVEL_Z
        * sigma_daily
        * math.sqrt(lead_time_days)
    )

    reorder_point = (
        daily_demand * lead_time_days + safety_stock
    )

    position = on_hand + on_order

    # No order is needed if enough stock is available
    if position >= reorder_point:
        return None

    raw = forecast_units_8w + safety_stock - position

    # Meet the minimum quantity and round to a full case pack
    order_qty = math.ceil(max(moq, raw) / case_pack) * case_pack

    order_value = round(order_qty * unit_cost, 2)

    if order_value <= APPROVAL_THRESHOLD_INR:
        status = "auto_approved"
    else:
        status = "pending"

    return {
        "daily_demand": round(daily_demand, 2),
        "safety_stock": round(safety_stock, 2),
        "reorder_point": round(reorder_point, 2),
        "inventory_position": position,
        "order_qty": order_qty,
        "order_value": order_value,
        "status": status
    }


if __name__ == "__main__":

    print("=" * 45)
    print("REORDER DECISION")
    print("=" * 45)

    result = reorder_decision(
        forecast_units_8w=560,
        sigma_daily=4,
        lead_time_days=5,
        moq=24,
        case_pack=6,
        unit_cost=280.0,
        on_hand=30,
        on_order=10
    )

    if result is None:
        print("No replenishment required.")
    else:
        for key, value in result.items():
            print(f"{key}: {value}")
