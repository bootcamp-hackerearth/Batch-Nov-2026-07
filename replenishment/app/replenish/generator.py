from collections import defaultdict
from datetime import timedelta
from decimal import Decimal
from statistics import pstdev

from flask import current_app
from sqlalchemy import func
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
    forecast_units = Decimal(str(weekly_demand)) * 8
    daily_demand = float(forecast_units) / 56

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

    if position >= reorder_point:
        order_qty = 0
    else:
        raw_order = forecast_units + Decimal(str(safety_stock)) - position
        order_qty = calculate_order_quantity(raw_order, case_pack, moq)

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
        "forecast_units_8w": float(forecast_units),
        "daily_demand": daily_demand,
        "safety_stock": safety_stock,
        "reorder_point": reorder_point,
        "inventory_position": position,
        "order_qty": order_qty,
        "order_value": order_value,
        "status": status
    }


def estimate_weekly_demand(forecasts):
    if len(forecasts) != 8 or any(
        row.week_start != forecasts[0].week_start + timedelta(weeks=i)
        for i, row in enumerate(forecasts)
    ):
        raise ValueError("Eight consecutive forecast weeks required")

    return sum(Decimal(str(row.units)) for row in forecasts) / 8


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

        last_sale = db.session.query(func.max(SalesDaily.sale_date)).scalar()

        if last_sale is not None:
            sales_rows = db.session.query(
                SalesDaily.sku_id,
                SalesDaily.store_id,
                SalesDaily.units
            ).filter(
                SalesDaily.sale_date.between(
                    last_sale - timedelta(days=55), last_sale
                )
            ).all()

            for row in sales_rows:
                sales_index[(row.sku_id, row.store_id)].append(row.units)

        for item in inventory:
            key = (
                item.sku_id,
                item.store_id
            )

            sku = products[item.sku_id]

            forecasts = forecast_index.get(key, [])

            try:
                weekly_demand = estimate_weekly_demand(forecasts)
            except ValueError:
                skipped += 1
                continue

            values = sales_index.get(key, [])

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
                f"Forecast next 8 weeks: {result['forecast_units_8w']:.2f} units",
                f"Safety stock for {sku.lead_time_days}-day lead time: "
                f"{result['safety_stock']:.2f} units",
                f"On hand and on order: {result['inventory_position']} units"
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