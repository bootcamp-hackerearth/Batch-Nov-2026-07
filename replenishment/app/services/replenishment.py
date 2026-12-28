import math
from datetime import timedelta
from statistics import pstdev
from decimal import Decimal

from flask import current_app

from app.extensions import db
from app.models import (
    SKU,
    Store,
    Forecast,
    ForecastRun,
    SalesDaily,
    ReplenishmentRec
)

from app.services.inventory import (
    calculate_replenishment,
    get_recommendation_status
)

from app.explanations.drivers import (
    generate_recommendation_drivers
)

import uuid


def get_latest_forecasts(sku_id, store_id):
    latest_run = (
        ForecastRun.query
        .join(
            Forecast,
            Forecast.run_id == ForecastRun.run_id
        )
        .filter(
            ForecastRun.status == "completed",
            Forecast.sku_id == sku_id,
            Forecast.store_id == store_id
        )
        .order_by(
            ForecastRun.created_at.desc(),
            ForecastRun.run_id.desc()
        )
        .first()
    )

    if latest_run is None:
        raise ValueError("No completed forecast available")

    forecasts = Forecast.query.filter_by(
        run_id=latest_run.run_id,
        sku_id=sku_id,
        store_id=store_id
    ).order_by(Forecast.week_start).all()

    horizon = current_app.config[
        "FORECAST_HORIZON_WEEKS"
    ]

    if len(forecasts) != horizon:
        raise ValueError("Incomplete forecast horizon")

    first_week = forecasts[0].week_start

    for index, forecast in enumerate(forecasts):
        expected_week = first_week + timedelta(
            weeks=index
        )

        if forecast.week_start != expected_week:
            raise ValueError("Forecast weeks are not continuous")

    return forecasts


def calculate_daily_sigma(
    sku_id,
    store_id,
    forecast_start
):
    start_date = forecast_start - timedelta(days=56)

    records = SalesDaily.query.filter(
        SalesDaily.sku_id == sku_id,
        SalesDaily.store_id == store_id,
        SalesDaily.sale_date >= start_date,
        SalesDaily.sale_date < forecast_start
    ).all()

    daily_lookup = {
        record.sale_date: record.units
        for record in records
    }

    daily_units = []

    for offset in range(56):
        sale_date = start_date + timedelta(
            days=offset
        )

        if sale_date not in daily_lookup:
            raise ValueError(
                "Complete 56-day daily sales history is required"
            )

        daily_units.append(daily_lookup[sale_date])

    return pstdev(daily_units)


def validate_stock_quantity(name, value):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a whole number")

    try:
        number = float(value)

    except (ValueError, TypeError):
        raise ValueError(f"{name} must be a valid number")

    if (
        not math.isfinite(number)
        or number < 0
        or not number.is_integer()
    ):
        raise ValueError(
            f"{name} must be a non-negative whole number"
        )

    return int(number)


def generate_replenishment(
    sku_id,
    store_id,
    on_hand,
    on_order
):
    on_hand = validate_stock_quantity(
        "on_hand", on_hand
    )

    on_order = validate_stock_quantity(
        "on_order", on_order
    )

    sku = db.session.get(SKU, sku_id)

    if sku is None:
        raise LookupError("SKU not found")

    store = db.session.get(Store, store_id)

    if store is None:
        raise LookupError("Store not found")

    if sku.is_discontinued:
        raise ValueError(
            "Recommendations are not allowed for discontinued SKUs"
        )

    forecasts = get_latest_forecasts(
        sku_id,
        store_id
    )

    forecast_units = sum(
        float(forecast.units)
        for forecast in forecasts
    )

    sigma_daily = calculate_daily_sigma(
        sku_id,
        store_id,
        forecasts[0].week_start
    )

    result = calculate_replenishment(
        forecast_units_next_8w=forecast_units,
        sigma_daily=sigma_daily,
        lead_time_days=sku.lead_time_days,
        on_hand=on_hand,
        on_order=on_order,
        case_pack=sku.case_pack,
        moq=sku.moq,
        service_level_z=current_app.config[
            "SERVICE_LEVEL_Z"
        ]
    )

    if result is None:
        return None

    order_value = (
        Decimal(result["order_qty"])
        * sku.unit_cost
    )

    status = get_recommendation_status(
        order_value,
        current_app.config[
            "APPROVAL_THRESHOLD_INR"
        ]
    )

    drivers = generate_recommendation_drivers(
        forecast_units_next_8w=forecast_units,
        daily_demand=result["daily_demand"],
        safety_stock=result["safety_stock"],
        reorder_point=result["reorder_point"],
        on_hand=on_hand,
        on_order=on_order
    )

    recommendation = ReplenishmentRec(
        rec_id=str(uuid.uuid4()),
        sku_id=sku_id,
        store_id=store_id,
        reorder_point=result["reorder_point"],
        safety_stock=result["safety_stock"],
        order_qty=result["order_qty"],
        order_value=order_value,
        status=status,
        drivers=drivers
    )

    db.session.add(recommendation)
    db.session.commit()

    return {
        "rec_id": recommendation.rec_id,
        "sku_id": sku_id,
        "store_id": store_id,
        "forecast_run_id": forecasts[0].run_id,
        "forecast_units_next_8w": round(
            forecast_units, 2
        ),
        "sigma_daily": round(sigma_daily, 2),
        "daily_demand": result["daily_demand"],
        "safety_stock": result["safety_stock"],
        "reorder_point": result["reorder_point"],
        "order_qty": result["order_qty"],
        "order_value": float(order_value),
        "status": status,
        "drivers": drivers
    }