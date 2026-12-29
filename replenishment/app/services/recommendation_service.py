"""Services for retrieving replenishment recommendations."""

from decimal import Decimal
import logging
from datetime import date, datetime, timedelta, timezone
from math import ceil, sqrt
from statistics import pstdev

from sqlalchemy import delete, func, select

from app.extensions import database
from app.db.models import (
    Approval, Forecast, Inventory, ReplenishmentRec, SalesDaily, Sku,
)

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


logger = logging.getLogger(__name__)


def order_in_transit(sku_id: str, store_id: str, lead_time_days: int) -> bool:
    """True if an approved order is still within its supplier lead time."""
    since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=lead_time_days)
    return database.session.execute(
        select(ReplenishmentRec.rec_id).where(
            ReplenishmentRec.sku_id == sku_id,
            ReplenishmentRec.store_id == store_id,
            ReplenishmentRec.status.in_(["approved", "auto_approved"]),
            ReplenishmentRec.created_at >= since,
        ).limit(1)
    ).first() is not None


def generate_recommendations(run, uplifts=None) -> int:
    """F-06 to F-09: recommend orders from this run's forecasts."""
    if run.horizon_weeks < 8:
        logger.warning("run %s: horizon under 8 weeks, no recommendations", run.run_id)
        return 0

    forecasts = {}
    for row in database.session.execute(
        select(Forecast)
        .where(Forecast.run_id == run.run_id, Forecast.is_holdout.is_(False))
        .order_by(Forecast.week_start)
    ).scalars():
        forecasts.setdefault((row.sku_id, row.store_id), []).append(row)

    # pending items from earlier runs are out of date; decided ones are kept
    database.session.execute(
        delete(ReplenishmentRec).where(ReplenishmentRec.status == "pending")
    )
    last_day = database.session.execute(select(func.max(SalesDaily.sale_date))).scalar_one()

    created = 0
    for (sku_id, store_id), rows in forecasts.items():
        sku = database.session.get(Sku, sku_id)
        stock = database.session.get(Inventory, (sku_id, store_id))
        if stock is None:
            logger.warning("no inventory for %s at %s, skipped", sku_id, store_id)
            continue

        units = float(sum(r.units for r in rows[:8]))
        safety = calculate_safety_stock(
            calculate_daily_demand_variation(sku_id, store_id, last_day),
            sku.lead_time_days,
        )
        reorder_point = calculate_reorder_point(units, safety, sku.lead_time_days)
        position = stock.on_hand + stock.on_order
        if position >= reorder_point or order_in_transit(sku_id, store_id, sku.lead_time_days):
            continue

        quantity = calculate_order_quantity(units + safety - position, sku.moq, sku.case_pack)
        value = quantity * sku.unit_cost

        forecast_text = f"Forecast next 8 weeks: {units:.0f} units"
        uplift = (uplifts or {}).get((sku_id, store_id), 0)
        if rows[0].provisional:
            forecast_text += " (new product estimate)"
        elif uplift >= 1:
            forecast_text += f" (includes {uplift:.0f} units of promotion uplift)"

        database.session.add(ReplenishmentRec(
            sku_id=sku_id,
            store_id=store_id,
            reorder_point=reorder_point,
            safety_stock=safety,
            order_qty=quantity,
            order_value=value,
            status=determine_recommendation_status(value),
            drivers=[
                forecast_text,
                f"Safety stock for {sku.lead_time_days}-day lead time: {safety:.0f} units",
                f"On hand and on order: {position} units",
            ],
        ))
        created += 1

    database.session.commit()
    logger.info("run %s: %s recommendations created", run.run_id, created)
    return created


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

    if reason is not None and not isinstance(reason, str):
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
    logger.info("recommendation %s %s by %s", rec_id, recommendation.status, approver)

    return "success"