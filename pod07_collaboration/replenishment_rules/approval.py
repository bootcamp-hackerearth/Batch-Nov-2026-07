from dataclasses import replace
from datetime import datetime
from decimal import Decimal

from replenishment_rules.config import APPROVAL_THRESHOLD_INR


def calculate_order_value(
    order_qty: int,
    unit_cost: Decimal
) -> Decimal:
    """Calculate the total replenishment order value."""

    if type(order_qty) is not int or order_qty < 0:
        raise ValueError(
            "Order quantity must be a non-negative integer"
        )

    if not isinstance(unit_cost, Decimal):
        raise ValueError("Unit cost must be a Decimal")

    if not unit_cost.is_finite() or unit_cost < 0:
        raise ValueError(
            "Unit cost must be finite and non-negative"
        )

    if unit_cost != unit_cost.quantize(Decimal("0.01")):
        raise ValueError(
            "Unit cost cannot have more than two decimal places"
        )

    return (order_qty * unit_cost).quantize(
        Decimal("0.01")
    )


def determine_approval_status(
    order_value: Decimal
) -> str:
    """Determine the initial recommendation approval status."""

    if not isinstance(order_value, Decimal):
        raise ValueError("Order value must be a Decimal")

    if not order_value.is_finite() or order_value < 0:
        raise ValueError(
            "Order value must be finite and non-negative"
        )

    if order_value <= APPROVAL_THRESHOLD_INR:
        return "auto_approved"

    return "pending"


def approve_recommendation(recommendation, approver):
    """Approve a pending recommendation manually."""

    if recommendation.status != "pending":
        raise ValueError(
            "Only pending recommendations can be approved"
        )

    if not isinstance(approver, str) or not approver.strip():
        raise ValueError("Approver is required")

    return replace(
        recommendation,
        status="approved",
        approver=approver,
        decided_at=datetime.now()
    )


def reject_recommendation(recommendation, approver, reason):
    """Reject a pending recommendation manually."""

    if recommendation.status != "pending":
        raise ValueError(
            "Only pending recommendations can be rejected"
        )

    if not isinstance(approver, str) or not approver.strip():
        raise ValueError("Approver is required")

    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("Rejection reason is required")

    return replace(
        recommendation,
        status="rejected",
        approver=approver,
        reason=reason,
        decided_at=datetime.now()
    )