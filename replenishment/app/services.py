
import csv
import io
from collections import defaultdict
from datetime import datetime, timedelta
from math import ceil, sqrt
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from app.extensions import db
from app.models import (
    SalesWeekly,
    SKU,
    Store,
    Forecast,
    ReplenishmentRec
)



def process_sales_csv(file_content):
    reader = csv.DictReader(io.StringIO(file_content))

    required_columns = {
        "sku_id",
        "store_id",
        "sale_date",
        "units",
        "net_sales"
    }

    if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
        raise ValueError("Invalid CSV columns")

    weekly_sales = defaultdict(
        lambda: {"units": 0, "net_sales": Decimal("0.00")}
    )

    rejected_rows = []

    for row_number, row in enumerate(reader, start=2):
        try:
            units = int(row["units"])
            net_sales = Decimal(row["net_sales"])

            if units < 0:
                rejected_rows.append({
                    "row": row_number,
                    "reason": "negative units"
                })
                continue

            if not net_sales.is_finite():
                rejected_rows.append({
                    "row": row_number,
                    "reason": "invalid net sales"
                })
                continue

            if net_sales < 0:
                rejected_rows.append({
                    "row": row_number,
                    "reason": "negative net sales"
                })
                continue

            sale_date = datetime.strptime(
                row["sale_date"], "%Y-%m-%d"
            ).date()

            week_start = sale_date.fromordinal(
                sale_date.toordinal() - sale_date.weekday()
            )

            sku_id = row["sku_id"].strip()
            store_id = row["store_id"].strip()

            key = (sku_id, store_id, week_start)

            weekly_sales[key]["units"] += units
            weekly_sales[key]["net_sales"] += net_sales

        except (ValueError, TypeError, InvalidOperation):
            rejected_rows.append({
                "row": row_number,
                "reason": "invalid row data"
            })

    rows_loaded = 0

    for (sku_id, store_id, week_start), values in weekly_sales.items():
        sku = db.session.get(SKU, sku_id)
        store = db.session.get(Store, store_id)

        if not sku or not store:
            rejected_rows.append({
                "sku_id": sku_id,
                "store_id": store_id,
                "reason": "SKU or Store not found"
            })
            continue

        sales = db.session.get(
            SalesWeekly,
            (sku_id, store_id, week_start)
        )

        if sales:
            sales.units += values["units"]
            sales.net_sales += values["net_sales"]
        else:
            sales = SalesWeekly(
                sku_id=sku_id,
                store_id=store_id,
                week_start=week_start,
                units=values["units"],
                net_sales=values["net_sales"],
                promo_flag=False,
                holiday_flag=False
            )
            db.session.add(sales)

        rows_loaded += 1

    db.session.commit()

    return rows_loaded, rejected_rows



def generate_forecasts(horizon_weeks=8):
    
    run_id = str(uuid4())

    skus = SKU.query.all()
    stores = Store.query.all()

    today = datetime.today().date()
    current_week = today - timedelta(days=today.weekday())

    total_forecasts = 0

    for sku in skus:

        # Calculate category average weekly units per store
        category_sales = (
            db.session.query(
                SalesWeekly.store_id,
                SalesWeekly.week_start,
                SalesWeekly.units
            )
            .join(SKU, SalesWeekly.sku_id == SKU.sku_id)
            .filter(SKU.category == sku.category)
            .all()
        )

        if not category_sales:
            continue

        category_average = (
            sum(row.units for row in category_sales)
            / len(category_sales)
        )

        for store in stores:

            # Get sales history for this SKU and store
            history = (
                SalesWeekly.query
                .filter_by(
                    sku_id=sku.sku_id,
                    store_id=store.store_id
                )
                .order_by(SalesWeekly.week_start.desc())
                .all()
            )

            if not history:
                continue

            # F-09: Fewer than 8 weeks means provisional
            is_provisional = len(history) < 8

            if is_provisional:
                forecast_units = Decimal(
                    str(round(category_average * 0.8, 2))
                )
            else:
                # Temporary fallback for SKUs with 8+ weeks.
                # Seasonal naive / LightGBM will be implemented separately.
                forecast_units = Decimal(
                    str(round(category_average, 2))
                )

            # Generate 8 weeks of forecasts
            for week_number in range(1, horizon_weeks + 1):

                forecast_week = current_week + timedelta(
                    weeks=week_number
                )

                forecast = Forecast(
                    run_id=run_id,
                    sku_id=sku.sku_id,
                    store_id=store.store_id,
                    week_start=forecast_week,
                    model="category_average",
                    units=forecast_units,
                    provisional=is_provisional
                )

                db.session.add(forecast)
                total_forecasts += 1

    db.session.commit()

    return run_id, total_forecasts
def calculate_replenishment(
    forecast_units_8w,
    sigma_daily,
    lead_time_days,
    moq,
    case_pack,
    unit_cost,
    on_hand,
    on_order
):
    if case_pack < 1:
        raise ValueError("case_pack must be at least 1")

    if not 1 <= lead_time_days <= 60:
        raise ValueError("lead_time_days must be between 1 and 60")

    if min(
        forecast_units_8w,
        sigma_daily,
        lead_time_days,
        moq,
        unit_cost,
        on_hand,
        on_order
    ) < 0:
        raise ValueError("Input values cannot be negative")

    daily_demand = forecast_units_8w / 56

    safety_stock = 1.65 * sigma_daily * sqrt(lead_time_days)

    reorder_point = (
        daily_demand * lead_time_days + safety_stock
    )

    position = on_hand + on_order

    if position >= reorder_point:
        return None

    raw_order_qty = forecast_units_8w + safety_stock - position

    order_qty = max(
        moq,
        ceil(raw_order_qty / case_pack) * case_pack
    )

    order_value = order_qty * unit_cost

    status = (
        "auto_approved"
        if order_value <= 50000
        else "pending"
    )

    return {
        "safety_stock": round(safety_stock, 2),
        "reorder_point": round(reorder_point, 2),
        "order_qty": order_qty,
        "order_value": round(order_value, 2),
        "status": status
    }
def calculate_wape(actuals, forecasts):
    if len(actuals) != len(forecasts):
        raise ValueError("Actuals and forecasts must have equal length")

    if not actuals:
        raise ValueError("Actuals cannot be empty")

    total_actuals = sum(actuals)

    if total_actuals == 0:
        raise ValueError("Total actuals cannot be zero")

    absolute_errors = sum(
        abs(actual - forecast)
        for actual, forecast in zip(actuals, forecasts)
    )

    wape = (absolute_errors / total_actuals) * 100

    return round(wape, 1)

def create_replenishment_recommendations(run_id, stock_inputs):
    from datetime import datetime, timezone
    from decimal import Decimal
    from uuid import uuid4

    from app.extensions import db
    from app.models import Forecast, SKU, Store, ReplenishmentRec

    if not isinstance(stock_inputs, list) or not stock_inputs:
        raise ValueError("stock_inputs must be a non-empty list")

    stock_map = {}

    required_fields = {
        "sku_id",
        "store_id",
        "on_hand",
        "on_order",
        "sigma_daily"
    }

    for item in stock_inputs:
        if not isinstance(item, dict):
            raise ValueError("Each stock input must be an object")

        if not required_fields.issubset(item):
            raise ValueError(
                "Each stock input must contain sku_id, store_id, "
                "on_hand, on_order and sigma_daily"
            )

        key = (item["sku_id"], item["store_id"])

        if key in stock_map:
            raise ValueError("Duplicate stock input")

        try:
            on_hand = float(item["on_hand"])
            on_order = float(item["on_order"])
            sigma_daily = float(item["sigma_daily"])
        except (TypeError, ValueError):
            raise ValueError("Stock values must be numeric")

        if any(
            not __import__("math").isfinite(value) or value < 0
            for value in (on_hand, on_order, sigma_daily)
        ):
            raise ValueError("Stock values must be finite and non-negative")

        if not db.session.get(SKU, item["sku_id"]):
            raise ValueError(f"SKU not found: {item['sku_id']}")

        if not db.session.get(Store, item["store_id"]):
            raise ValueError(f"Store not found: {item['store_id']}")

        stock_map[key] = {
            "on_hand": on_hand,
            "on_order": on_order,
            "sigma_daily": sigma_daily
        }

    forecasts = (
        db.session.query(
            Forecast.sku_id,
            Forecast.store_id,
            db.func.sum(Forecast.units).label("forecast_units"),
            db.func.count(Forecast.week_start).label("week_count")
        )
        .filter(Forecast.run_id == run_id)
        .group_by(Forecast.sku_id, Forecast.store_id)
        .all()
    )

    if not forecasts:
        raise ValueError("No forecasts found for this run")

    created = []

    try:
        for row in forecasts:
            key = (row.sku_id, row.store_id)

            if key not in stock_map:
                continue

            if row.week_count != 8:
                raise ValueError(
                    "Each SKU/store must have exactly 8 forecast weeks"
                )

            sku = db.session.get(SKU, row.sku_id)

            if not sku:
                raise ValueError(f"SKU not found: {row.sku_id}")

            if None in (
                sku.case_pack,
                sku.moq,
                sku.lead_time_days,
                sku.unit_cost
            ):
                raise ValueError(
                    f"Missing replenishment details for SKU: {row.sku_id}"
                )

            stock = stock_map[key]

            result = calculate_replenishment(
                forecast_units_8w=float(row.forecast_units),
                sigma_daily=stock["sigma_daily"],
                lead_time_days=sku.lead_time_days,
                moq=sku.moq,
                case_pack=sku.case_pack,
                unit_cost=float(sku.unit_cost),
                on_hand=stock["on_hand"],
                on_order=stock["on_order"]
            )

            if result is None:
                continue

            recommendation = ReplenishmentRec(
                rec_id=str(uuid4()),
                sku_id=row.sku_id,
                store_id=row.store_id,
                created_at=datetime.now(timezone.utc),
                reorder_point=Decimal(str(result["reorder_point"])),
                safety_stock=Decimal(str(result["safety_stock"])),
                order_qty=result["order_qty"],
                order_value=Decimal(str(result["order_value"])),
                status=result["status"],
                drivers={
                    "forecast_run_id": run_id,
                    "forecast_units_8w": float(row.forecast_units),
                    "sigma_daily": stock["sigma_daily"],
                    "on_hand": stock["on_hand"],
                    "on_order": stock["on_order"]
                }
            )

            db.session.add(recommendation)
            created.append(recommendation)

        db.session.commit()
        return created

    except Exception:
        db.session.rollback()
        raise
