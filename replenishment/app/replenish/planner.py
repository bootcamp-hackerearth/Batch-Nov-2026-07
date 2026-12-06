"""F-06 for many SKU-stores: turns forecasts, sales history and stock into reorder decisions."""
import logging
import statistics
from dataclasses import dataclass
from datetime import date, timedelta
from typing import AbstractSet, Dict, List, Mapping, Tuple

from app.domain.sku import SKU
from app.replenish.rules import FORECAST_DAYS, ReorderDecision, explain_drivers, reorder_decision

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PlannedOrder:
    sku_id: str
    store_id: str
    decision: ReorderDecision
    drivers: Tuple[str, ...] = ()       # top three reasons (F-08)
    sigma_daily: float = 0.0            # the sigma used for safety stock (checked for R-02)


def forecast_totals(forecasts: Mapping[Tuple[str, str, date], Tuple[float, str]]
                    ) -> Dict[Tuple[str, str], float]:
    """Add up the forecast weeks per SKU-store: the forecast_units_8w input of F-06."""
    totals: Dict[Tuple[str, str], float] = {}
    for (sku, store, _week), (units, _model) in forecasts.items():
        totals[(sku, store)] = totals.get((sku, store), 0) + units
    return totals


class ReplenishmentPlanner:
    """Runs the F-06 reorder decision for every SKU-store that has a forecast."""

    def __init__(self, skus: Mapping[str, SKU],
                 inventory: Mapping[Tuple[str, str], Tuple[float, float]],
                 daily_units: Mapping[Tuple[str, str, date], float],
                 first_forecast_day: date):
        self._skus = skus
        self._inventory = inventory
        self._daily = daily_units
        self._origin = first_forecast_day
        self.skipped: List[str] = []

    def sigma_daily(self, sku_id: str, store_id: str) -> float:
        """Standard deviation of daily units over the last 56 days (zero-sales days count)."""
        days = [self._origin - timedelta(days=k) for k in range(1, FORECAST_DAYS + 1)]
        return statistics.pstdev(self._daily.get((sku_id, store_id, d), 0) for d in days)

    def plan(self, totals: Mapping[Tuple[str, str], float],
             provisional: AbstractSet[Tuple[str, str]] = frozenset()) -> List[PlannedOrder]:
        """One PlannedOrder per SKU-store that needs stock. No forecast row, no order (R-08).

        provisional lists the SKU-stores whose forecast is provisional (F-09); it only
        changes the wording of the forecast driver (F-08).
        """
        self.skipped = []
        orders = []
        for (sku_id, store_id), forecast_8w in sorted(totals.items()):
            sku = self._skus.get(sku_id)
            stock = self._inventory.get((sku_id, store_id))
            if sku is None or stock is None:
                reason = "unknown SKU" if sku is None else "no inventory record"
                self.skipped.append(f"{sku_id}/{store_id}: {reason}")
                logger.warning("skipped %s/%s: %s", sku_id, store_id, reason)
                continue
            sigma = self.sigma_daily(sku_id, store_id)
            decision = reorder_decision(
                forecast_units_8w=forecast_8w,
                sigma_daily=sigma,
                lead_time_days=sku.lead_time_days, moq=sku.moq, case_pack=sku.case_pack,
                unit_cost=sku.unit_cost, on_hand=stock[0], on_order=stock[1],
            )
            if decision is None:
                continue
            drivers = explain_drivers(
                forecast_8w, decision.safety_stock, sku.lead_time_days, stock[0], stock[1],
                decision.order_qty, sku.moq, sku.case_pack,
                provisional=(sku_id, store_id) in provisional,
            )
            orders.append(PlannedOrder(sku_id, store_id, decision, tuple(drivers), sigma))
        return orders
