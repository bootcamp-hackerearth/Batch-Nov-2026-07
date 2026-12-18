
from dataclasses import replace
from datetime import datetime
from replenishment_rules.config import APPROVAL_THRESHOLD_INR


def determine_approval_status(recommendation):
    if recommendation.order_value <= APPROVAL_THRESHOLD_INR:
        return replace(recommendation, status="approved")

    return replace(recommendation, status="pending")


def approve_recommendation(recommendation, approver):
    if recommendation.status != "pending":
        raise ValueError("Only pending recommendations can be approved")

    if not approver:
        raise ValueError("Approver is required")

    return replace(
        recommendation,
        status="approved",
        approver=approver,
        decided_at=datetime.now()
    )


def reject_recommendation(recommendation, approver, reason):
    if recommendation.status != "pending":
        raise ValueError("Only pending recommendations can be rejected")

    if not approver:
        raise ValueError("Approver is required")

    if not reason:
        raise ValueError("Rejection reason is required")

    return replace(
        recommendation,
        status="rejected",
        approver=approver,
        reason=reason,
        decided_at=datetime.now()
    )
