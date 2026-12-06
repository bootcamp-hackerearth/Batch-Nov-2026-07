"""Enforcement of the business rules R-01, R-02 and R-03 before a recommendation is stored.

The numbers here are the rule values from the BRD. They are deliberately NOT read from
config, so a changed setting or a stray override cannot silently break a rule.
"""
import math
from decimal import Decimal

from app.domain.sku import SKU
from app.replenish.planner import PlannedOrder

R01_APPROVAL_THRESHOLD_INR = Decimal("50000")    # R-01
R02_SERVICE_LEVEL_Z = 1.65                        # R-02: 95 percent service level
R04_MIN_HISTORY_WEEKS = 8                         # R-04: fewer weeks than this is provisional
R06_HORIZON_WEEKS = 8                             # R-06: forecast horizon


class ReplenishmentRuleError(Exception):
    """A business rule was broken. Catch this to catch every rule error."""
    rule_id = "R-??"

    def __str__(self) -> str:
        return f"[{self.rule_id}] {super().__str__()}"


class ApprovalRuleViolation(ReplenishmentRuleError):
    """R-01: approval threshold is 50,000 INR."""
    rule_id = "R-01"


class SafetyStockRuleViolation(ReplenishmentRuleError):
    """R-02: z = 1.65 in every safety stock calculation."""
    rule_id = "R-02"


class OrderQuantityRuleViolation(ReplenishmentRuleError):
    """R-03: order_qty is a multiple of case_pack and never below moq."""
    rule_id = "R-03"


class ProvisionalRuleViolation(ReplenishmentRuleError):
    """R-04: a SKU-store with fewer than 8 weeks of history must be provisional."""
    rule_id = "R-04"


class NegativeUnitsViolation(ReplenishmentRuleError):
    """R-05: negative units are only allowed in the returns feed."""
    rule_id = "R-05"


class HorizonRuleViolation(ReplenishmentRuleError):
    """R-06: the forecast horizon is 8 weeks."""
    rule_id = "R-06"


class ModelChoiceViolation(ReplenishmentRuleError):
    """R-07: a model is used only if its holdout WAPE beats the baseline."""
    rule_id = "R-07"


class DiscontinuedSkuViolation(ReplenishmentRuleError):
    """R-08: no recommendation for a SKU-store without a forecast."""
    rule_id = "R-08"


def verify_order(order: PlannedOrder, sku: SKU) -> None:
    """Re-derive R-01, R-02 and R-03 from the raw inputs; raise on the first mismatch."""
    d = order.decision

    # R-01: order value is qty x unit cost; up to 50,000 INR is auto-approved, above is pending
    expected_value = (Decimal(d.order_qty) * sku.unit_cost).quantize(Decimal("0.01"))
    if d.order_value != expected_value:
        raise ApprovalRuleViolation(
            f"{sku.sku_id}: order value {d.order_value} is not qty x unit cost ({expected_value})")
    expected_status = "auto_approved" if expected_value <= R01_APPROVAL_THRESHOLD_INR else "pending"
    if d.status != expected_status:
        raise ApprovalRuleViolation(
            f"{sku.sku_id}: value {expected_value} INR must be {expected_status}, got {d.status}")

    # R-02: safety stock must use z = 1.65
    expected_stock = round(R02_SERVICE_LEVEL_Z * order.sigma_daily * math.sqrt(sku.lead_time_days), 2)
    if abs(d.safety_stock - expected_stock) > 0.005:
        raise SafetyStockRuleViolation(
            f"{sku.sku_id}: safety stock {d.safety_stock} does not use z={R02_SERVICE_LEVEL_Z} "
            f"(expected {expected_stock})")

    # R-03: multiple of case_pack, never below moq
    if d.order_qty < sku.moq:
        raise OrderQuantityRuleViolation(f"{sku.sku_id}: order_qty {d.order_qty} is below moq {sku.moq}")
    if d.order_qty % sku.case_pack != 0:
        raise OrderQuantityRuleViolation(
            f"{sku.sku_id}: order_qty {d.order_qty} is not a multiple of case_pack {sku.case_pack}")
