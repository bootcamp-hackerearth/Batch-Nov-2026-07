#Replenishment rules (F-06): reorder decision for one SKU-store (TDD section 15).
import math
from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional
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

# --- F-08 Explanations: the top three drivers of a recommendation, as text ---
def _whole(value: float) -> int:
    """Round half up to a whole number of units."""
    return int(math.floor(value + 0.5))


def _units(value: float) -> str:
    """'1 unit' or '15 units'."""
    n = _whole(value)
    return f"{n} unit" if n == 1 else f"{n} units"


@dataclass(frozen=True)
class Driver:
    """One reason behind an order. A value object: equal drivers are interchangeable."""
    order: int       # fixed display position (0 = forecast, 1 = safety stock, 2 = stock, 3 = pack)
    impact: float    # units this driver moves the order by (used only for ranking)
    text: str

    def __str__(self) -> str:
        return self.text

    def __lt__(self, other: "Driver") -> bool:
        """a < b means a is less important than b; ties go to the earlier display position."""
        if not isinstance(other, Driver):
            return NotImplemented
        return (abs(self.impact), -self.order) < (abs(other.impact), -other.order)


def explain_drivers(forecast_units_8w: float, safety_stock: float, lead_time_days: int,
                    on_hand: float, on_order: float, order_qty: int, moq: int,
                    case_pack: int, provisional: bool = False, limit: int = 3) -> List[str]:
    """The `limit` biggest drivers of order_qty, as planner-friendly text lines."""
    position = on_hand + on_order
    raw = forecast_units_8w + safety_stock - position
    forecast_text = f"Forecast next 8 weeks: {_units(forecast_units_8w)}"
    if provisional:
        forecast_text += " (provisional, new product)"
    candidates = [
        Driver(0, forecast_units_8w, forecast_text),
        Driver(1, safety_stock,
               f"Safety stock for {lead_time_days}-day lead time: {_units(safety_stock)}"),
        Driver(2, -position, f"On hand and on order: {_units(position)}"),
    ]
    extra = order_qty - max(raw, 0)
    if math.ceil(moq / case_pack) > math.ceil(round(max(raw, 0), 6) / case_pack):
        candidates.append(Driver(3, extra, f"Minimum order quantity applies: {_units(moq)}"))
    elif _whole(extra) >= 1:
        candidates.append(Driver(3, extra,
                                 f"Rounded up to case pack of {case_pack}: +{_units(extra)}"))
    top = sorted(candidates, reverse=True)[:limit]
    return [str(d) for d in sorted(top, key=lambda d: d.order)]