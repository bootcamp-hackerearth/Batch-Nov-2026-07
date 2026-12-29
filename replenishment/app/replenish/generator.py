from collections import defaultdict
from datetime import timedelta
from decimal import Decimal
from statistics import pstdev

from flask import current_app
from sqlalchemy.orm import defer

from app.extensions import db

from app.db_models import (
    SKU,
    Inventory,
    SalesDaily,
    Forecast,
    ForecastRun,
    ReplenishmentRec,
    PurchaseOrder
)

from app.approval.audit import create_automatic_approval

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


def estimate_weekly_demand(forecasts, lead_time):
    remaining = lead_time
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

    return (demand / lead_time) * 7


def get_active_recommendation_keys():

    active_rows = db.session.query(
        ReplenishmentRec.sku_id,
        ReplenishmentRec.store_id
    ).filter(
        ReplenishmentRec.status.in_([
            "pending",
            "approved",
            "auto_approved"
        ]),
        ~db.session.query(
            PurchaseOrder.order_id
        ).filter(
            PurchaseOrder.rec_id
            == ReplenishmentRec.rec_id
        ).exists()
    ).all()

    return {
        (row.sku_id, row.store_id)
        for row in active_rows
    }


def generate_recommendations():
    created = 0
    not_required = 0
    skipped = 0
    pending = 0
    auto_approved = 0

    try:
        # Serialize generation and order operations
        # using inventory locks.
        inventory = Inventory.query.order_by(
            Inventory.sku_id,
            Inventory.store_id
        ).with_for_update().all()

        run = ForecastRun.query.filter_by(
            status="completed"
        ).order_by(
            ForecastRun.created_at.desc(),
            ForecastRun.run_id.desc()
        ).first()

        if run is None:
            raise ValueError(
                "No completed forecast run"
            )

        products = {
            sku.sku_id: sku
            for sku in SKU.query.all()
        }

        forecast_rows = Forecast.query.filter_by(
            run_id=run.run_id
        ).options(
            defer(Forecast.explanation)
        ).order_by(
            Forecast.sku_id,
            Forecast.store_id,
            Forecast.week_start
        ).all()

        forecast_index = defaultdict(list)

        for forecast in forecast_rows:
            key = (
                forecast.sku_id,
                forecast.store_id
            )

            forecast_index[key].append(forecast)

        active_keys = get_active_recommendation_keys()

        sales_index = defaultdict(list)

        if forecast_rows:
            earliest = min(
                row.week_start
                for row in forecast_rows
            )

            latest = max(
                rows[0].week_start
                for rows in forecast_index.values()
            )

            sales_rows = db.session.query(
                SalesDaily.sku_id,
                SalesDaily.store_id,
                SalesDaily.sale_date,
                SalesDaily.units
            ).filter(
                SalesDaily.sale_date >= (
                    earliest - timedelta(days=28)
                ),
                SalesDaily.sale_date < latest
            ).all()

            for row in sales_rows:
                key = (
                    row.sku_id,
                    row.store_id
                )

                sales_index[key].append(
                    (row.sale_date, row.units)
                )

        for item in inventory:
            key = (
                item.sku_id,
                item.store_id
            )

            sku = products[item.sku_id]

            forecasts = forecast_index.get(key, [])

            if not forecasts:
                skipped += 1
                continue

            weekly_demand = estimate_weekly_demand(
                forecasts,
                sku.lead_time_days
            )

            end = forecasts[0].week_start
            start = end - timedelta(days=28)

            values = [
                units
                for sale_date, units
                in sales_index.get(key, [])
                if start <= sale_date < end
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
                z=current_app.config[
                    "SERVICE_LEVEL_Z"
                ],
                threshold=current_app.config[
                    "APPROVAL_THRESHOLD_INR"
                ]
            )

            if result["order_qty"] == 0:
                not_required += 1
                continue

            if key in active_keys:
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

            active_keys.add(key)

            if result["status"] == "pending":
                pending += 1

            else:
                create_automatic_approval(
                    recommendation
                )

                auto_approved += 1

        inventory_count = len(inventory)

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return {
        "inventory_records": inventory_count,
        "created": created,
        "not_required": not_required,
        "skipped": skipped,
        "pending": pending,
        "auto_approved": auto_approved
    }