#Replenishment rules (F-06): reorder decision for one SKU-store (TDD section 15).
import math
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional
from app import config

FORECAST_DAYS = 56  # 8 weeks x 7 days

@dataclass(frozen=True)
class ReorderDecision:
    daily_demand: float
    safety_stock: float
    reorder_point: float
    order_qty: int
    order_value: Decimal
    status: str  # auto_approved or pending

def calc_safety_stock(sigma_daily: float, lead_time_days: int,
                      z: float = config.SERVICE_LEVEL_Z) -> float:
    #safety_stock = z x sigma_daily x sqrt(lead_time_days), reported to 2 decimals (R-02).
    return round(z * sigma_daily * math.sqrt(lead_time_days), 2)
    
#Round up to a multiple of case_pack and never go below moq (R-03).
def order_quantity(raw: float, moq: int, case_pack: int) -> int:
    packs_needed = math.ceil(round(max(raw, 0), 6) / case_pack)
    packs_for_moq = math.ceil(moq / case_pack)
    return max(packs_needed, packs_for_moq) * case_pack

def approval_status(order_value: Decimal,
                    threshold: int = config.APPROVAL_THRESHOLD_INR) -> str:
    #auto_approved when order_value <= threshold, otherwise pending (R-01).
    return "auto_approved" if order_value <= Decimal(threshold) else "pending"


def reorder_decision(forecast_units_8w: float, sigma_daily: float,
                     lead_time_days: int, moq: int, case_pack: int,
                     unit_cost, on_hand: float, on_order: float,
                     z: float = config.SERVICE_LEVEL_Z,
                     threshold: int = config.APPROVAL_THRESHOLD_INR,
                     ) -> Optional[ReorderDecision]:
    #Return a ReorderDecision, or None when no recommendation is needed.
    if case_pack < 1:
        raise ValueError("case_pack must be 1 or more")
    if not 1 <= lead_time_days <= 60:
        raise ValueError("lead_time_days must be between 1 and 60")
    if min(forecast_units_8w, sigma_daily, moq, on_hand, on_order) < 0:
        raise ValueError("forecast, sigma, moq, on_hand and on_order cannot be negative")

    daily_demand = forecast_units_8w / FORECAST_DAYS
    safety_stock = calc_safety_stock(sigma_daily, lead_time_days, z)
    reorder_point = daily_demand * lead_time_days + safety_stock
    position = on_hand + on_order
    if position >= reorder_point:
        return None  # enough stock: no recommendation

    raw = forecast_units_8w + safety_stock - position
    qty = order_quantity(raw, moq, case_pack)
    if qty == 0:
        return None
    order_value = (Decimal(qty) * Decimal(str(unit_cost))).quantize(Decimal("0.01"))
    return ReorderDecision(
        daily_demand=round(daily_demand, 2),
        safety_stock=safety_stock,
        reorder_point=round(reorder_point, 2),
        order_qty=qty,
        order_value=order_value,
        status=approval_status(order_value, threshold),
    )