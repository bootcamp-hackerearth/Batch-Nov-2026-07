from datetime import timedelta
from decimal import Decimal
from statistics import pstdev

from flask import current_app

from app.extensions import db

from app.db_models import (
    SKU,
    Inventory,
    SalesDaily,
    Forecast,
    ForecastRun,
    ReplenishmentRec
)

from app.replenish.rules import (
    calculate_safety_stock,
    calculate_reorder_point,
    calculate_order_quantity
)


def calculate_recommendation(
    weekly_demand,
    sigma_daily,
    lead_time,
    on_hand,
    on_order,
    case_pack,
    moq,
    unit_cost,
    z=1.65,
    threshold=50000
):
    daily_demand = float(weekly_demand) / 7

    safety_stock = calculate_safety_stock(
        sigma_daily,
        lead_time,
        z
    )

    reorder_point = calculate_reorder_point(
        daily_demand,
        lead_time,
        safety_stock
    )

    position = on_hand + on_order

    raw_order = reorder_point - position

    if raw_order <= 0:
        order_qty = 0
    else:
        order_qty = calculate_order_quantity(
            raw_order,
            case_pack,
            moq
        )

    order_value = (
        Decimal(str(unit_cost)) * order_qty
    ).quantize(Decimal("0.01"))

    if order_qty == 0:
        status = "not_required"
    elif order_value > Decimal(str(threshold)):
        status = "pending"
    else:
        status = "auto_approved"

    return {
        "daily_demand": daily_demand,
        "safety_stock": safety_stock,
        "reorder_point": reorder_point,
        "inventory_position": position,
        "order_qty": order_qty,
        "order_value": order_value,
        "status": status
    }


def generate_recommendations():
    run = ForecastRun.query.filter_by(
        status="completed"
    ).order_by(
        ForecastRun.created_at.desc()
    ).first()

    if run is None:
        raise ValueError("No completed forecast run")

    inventory = Inventory.query.all()

    created = 0
    not_required = 0
    skipped = 0
    pending = 0
    auto_approved = 0

    try:
        for item in inventory:
            sku = db.session.get(SKU, item.sku_id)

            forecasts = Forecast.query.filter_by(
                run_id=run.run_id,
                sku_id=item.sku_id,
                store_id=item.store_id
            ).order_by(
                Forecast.week_start
            ).all()

            if not forecasts:
                skipped += 1
                continue

            first = forecasts[0]

            # Estimate average daily demand over
            # the supplier's lead-time period.
            remaining = sku.lead_time_days
            demand = 0.0

            for forecast in forecasts:
                days = min(remaining, 7)

                demand += (
                    float(forecast.units) / 7
                ) * days

                remaining -= days

                if remaining == 0:
                    break

            if remaining > 0:
                demand += (
                    float(forecasts[-1].units) / 7
                ) * remaining

            weekly_demand = (
                demand / sku.lead_time_days
            ) * 7

            end = first.week_start
            start = end - timedelta(days=28)

            daily_sales = SalesDaily.query.filter(
                SalesDaily.sku_id == item.sku_id,
                SalesDaily.store_id == item.store_id,
                SalesDaily.sale_date >= start,
                SalesDaily.sale_date < end
            ).all()

            values = [
                row.units for row in daily_sales
            ]

            sigma = (
                pstdev(values)
                if len(values) >= 2 else 0
            )

            result = calculate_recommendation(
                weekly_demand=weekly_demand,
                sigma_daily=sigma,
                lead_time=sku.lead_time_days,
                on_hand=item.on_hand,
                on_order=item.on_order,
                case_pack=sku.case_pack,
                moq=sku.moq,
                unit_cost=sku.unit_cost,
                z=current_app.config["SERVICE_LEVEL_Z"],
                threshold=current_app.config[
                    "APPROVAL_THRESHOLD_INR"
                ]
            )

            if result["order_qty"] == 0:
                not_required += 1
                continue

            # Avoid duplicate active purchase
            # recommendations for the same item.
            existing = ReplenishmentRec.query.filter(
                ReplenishmentRec.sku_id == item.sku_id,
                ReplenishmentRec.store_id == item.store_id,
                ReplenishmentRec.status.in_([
                    "pending",
                    "approved",
                    "auto_approved"
                ])
            ).first()

            if existing:
                skipped += 1
                continue

            drivers = [
                (
                    "Inventory position: "
                    f"{result['inventory_position']} units"
                ),
                (
                    "Expected daily demand: "
                    f"{result['daily_demand']:.2f} units"
                ),
                (
                    "Safety stock requirement: "
                    f"{result['safety_stock']:.2f} units"
                )
            ]

            recommendation = ReplenishmentRec(
                sku_id=item.sku_id,
                store_id=item.store_id,
                reorder_point=result["reorder_point"],
                safety_stock=result["safety_stock"],
                order_qty=result["order_qty"],
                order_value=result["order_value"],
                status=result["status"],
                drivers=drivers
            )

            db.session.add(recommendation)

            created += 1

            if result["status"] == "pending":
                pending += 1
            else:
                auto_approved += 1

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return {
        "inventory_records": len(inventory),
        "created": created,
        "not_required": not_required,
        "skipped": skipped,
        "pending": pending,
        "auto_approved": auto_approved
    }