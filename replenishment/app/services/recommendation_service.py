"""Services for retrieving replenishment recommendations."""

from decimal import Decimal
from datetime import date, timedelta
from math import ceil, sqrt
from statistics import pstdev

from sqlalchemy import select

from app.extensions import database
from app.db.models import Approval, ReplenishmentRec, SalesDaily

VALID_STATUSES = {
    "pending",
    "approved",
    "rejected",
    "auto_approved",
}

APPROVAL_THRESHOLD = Decimal("50000.00")


def determine_recommendation_status(order_value: Decimal) -> str:
    """Determine recommendation status based on the approval threshold."""

    if order_value <= APPROVAL_THRESHOLD:
        return "auto_approved"

    return "pending"

def calculate_safety_stock(
    sigma_daily: float,
    lead_time_days: int,
    z: float = 1.65,
) -> float:
    """Calculate safety stock using daily demand variation."""

    return round(z * sigma_daily * sqrt(lead_time_days), 2)

def calculate_reorder_point(
    forecast_units_8w: float, safety_stock: float, lead_time_days: int
) -> float:
    """Daily demand over the lead time, plus safety stock (F-06)."""
    return round(forecast_units_8w / 56 * lead_time_days + safety_stock, 2)


def calculate_daily_demand_variation(
    sku_id: str,
    store_id: str,
    end_date: date | None = None,
) -> float:
    """Calculate daily demand standard deviation over the last 56 days."""

    if end_date is None:
        end_date = date.today()

    start_date = end_date - timedelta(days=55)

    query = select(SalesDaily).where(
        SalesDaily.sku_id == sku_id,
        SalesDaily.store_id == store_id,
        SalesDaily.sale_date >= start_date,
        SalesDaily.sale_date <= end_date,
    )

    records = database.session.execute(query).scalars().all()

    daily_units = {
        record.sale_date: record.units
        for record in records
    }

    daily_values = [
        daily_units.get(start_date + timedelta(days=day), 0)
        for day in range(56)
    ]

    return round(pstdev(daily_values), 2)

def calculate_order_quantity(
    raw_quantity: float,
    moq: int,
    case_pack: int,
) -> int:
    """Round order quantity up to a case-pack multiple, respecting MOQ."""

    quantity = max(raw_quantity, moq)

    return int(ceil(quantity / case_pack) * case_pack)


def get_recommendations(status: str = "pending"):
    """Retrieve replenishment recommendations by status."""

    if status not in VALID_STATUSES:
        return None

    query = select(ReplenishmentRec).where(
        ReplenishmentRec.status == status
    )

    recommendations = database.session.execute(query).scalars().all()

    return recommendations


def decide_recommendation(
    rec_id: str,
    approver: str,
    decision: str,
    reason: str | None = None,
):
    """Approve or reject a pending replenishment recommendation."""

    recommendation = database.session.get(ReplenishmentRec, rec_id)

    if recommendation is None:
        return "not_found"

    if recommendation.status != "pending":
        return "not_pending"

    if decision not in {"approve", "reject"}:
        return "invalid_decision"

    if decision == "reject" and not (
        isinstance(reason, str) and reason.strip()
    ):
        return "reason_required"

    approval = Approval(
        rec_id=rec_id,
        approver=approver,
        decision=decision,
        reason=reason,
    )

    recommendation.status = (
        "approved" if decision == "approve" else "rejected"
    )

    database.session.add(approval)
    database.session.commit()

    return "success"