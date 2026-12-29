import csv
import io
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from math import ceil, sqrt, isfinite
from decimal import Decimal, InvalidOperation
from uuid import uuid4

import lightgbm as lgb

from app.extensions import db
from app.models import SalesImport
from app.models import (
    SalesWeekly,
    SKU,
    Store,
    Forecast,
    ReplenishmentRec
)


logger = logging.getLogger(__name__)


def build_sales_features(history):
    """
    Generate weekly features for one SKU and Store:
    lag 1, lag 4, lag 52, rolling mean of the previous 4 weeks,
    and ISO week number.
    """
    weekly_units = {
        row.week_start: float(row.units)
        for row in history
    }

    features = []

    for row in sorted(history, key=lambda item: item.week_start):
        week = row.week_start

        lag_1_week = weekly_units.get(week - timedelta(weeks=1))
        lag_4_weeks = weekly_units.get(week - timedelta(weeks=4))
        lag_52_weeks = weekly_units.get(week - timedelta(weeks=52))

        previous_4_weeks = [
            weekly_units.get(week - timedelta(weeks=offset))
            for offset in range(1, 5)
        ]

        rolling_mean_4_weeks = (
            sum(previous_4_weeks) / 4
            if all(value is not None for value in previous_4_weeks)
            else None
        )

        features.append({
            "sku_id": row.sku_id,
            "store_id": row.store_id,
            "week_start": week,
            "lag_1_week": lag_1_week,
            "lag_4_weeks": lag_4_weeks,
            "lag_52_weeks": lag_52_weeks,
            "rolling_mean_4_weeks": rolling_mean_4_weeks,
            "week_of_year": week.isocalendar().week
        })

    return features


def process_sales_csv(file_content, file_hash=None, file_name=None):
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

            week_start = sale_date - timedelta(days=sale_date.weekday())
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
            db.session.add(SalesWeekly(
                sku_id=sku_id,
                store_id=store_id,
                week_start=week_start,
                units=values["units"],
                net_sales=values["net_sales"],
                promo_flag=False,
                holiday_flag=False
            ))

        rows_loaded += 1

    if file_hash and rows_loaded > 0:
        db.session.add(SalesImport(
            file_hash=file_hash,
            file_name=(file_name or "uploaded.csv")[:255]
        ))

    db.session.commit()
    return rows_loaded, rejected_rows




def _train_lightgbm_model(training_records, sales_lookup):
    """Train a LightGBM model using weekly demand features."""
    feature_rows = []

    for sales, category in training_records:
        week = sales.week_start

        lag_1 = sales_lookup.get((
            sales.sku_id, sales.store_id, week - timedelta(weeks=1)
        ))
        lag_4 = sales_lookup.get((
            sales.sku_id, sales.store_id, week - timedelta(weeks=4)
        ))
        lag_52 = sales_lookup.get((
            sales.sku_id, sales.store_id, week - timedelta(weeks=52)
        ))

        previous_four = [
            sales_lookup.get((
                sales.sku_id, sales.store_id,
                week - timedelta(weeks=i)
            ))
            for i in range(1, 5)
        ]

        if lag_1 is None or lag_4 is None:
            continue

        rolling_mean = (
            sum(previous_four) / 4
            if all(value is not None for value in previous_four)
            else lag_1
        )

        feature_rows.append((
            [
                lag_1,
                lag_4,
                lag_52 if lag_52 is not None else lag_1,
                rolling_mean,
                week.isocalendar().week,
                int(sales.promo_flag),
                int(sales.holiday_flag)
            ],
            float(sales.units)
        ))

    if len(feature_rows) < 10:
        return None

    X = [item[0] for item in feature_rows]
    y = [item[1] for item in feature_rows]

    model = lgb.LGBMRegressor(
        n_estimators=100,
        learning_rate=0.05,
        max_depth=5,
        num_leaves=15,
        random_state=42,
        verbosity=-1
    )

    model.fit(X, y)
    return model


def _lightgbm_features(sku_id, store_id, week, sales_lookup):
    lag_1 = sales_lookup.get((
        sku_id, store_id, week - timedelta(weeks=1)
    ), 0.0)
    lag_4 = sales_lookup.get((
        sku_id, store_id, week - timedelta(weeks=4)
    ), lag_1)
    lag_52 = sales_lookup.get((
        sku_id, store_id, week - timedelta(weeks=52)
    ), lag_1)

    previous_four = [
        sales_lookup.get((
            sku_id, store_id, week - timedelta(weeks=i)
        ))
        for i in range(1, 5)
    ]

    rolling_mean = (
        sum(previous_four) / 4
        if all(value is not None for value in previous_four)
        else lag_1
    )

    return [[
        lag_1,
        lag_4,
        lag_52,
        rolling_mean,
        week.isocalendar().week,
        0,
        0
    ]]
def _evaluate_forecast_models(category=None):
    """Compare Category Average, Seasonal Naive and LightGBM using an 8-week holdout."""
    records_query = (
        db.session.query(SalesWeekly, SKU.category)
        .join(SKU, SalesWeekly.sku_id == SKU.sku_id)
    )

    if category:
        records_query = records_query.filter(SKU.category == category)

    records = (
        records_query
        .order_by(SalesWeekly.week_start.asc())
        .all()
    )

    empty_details = {
        "category_average_records_compared": 0,
        "category_average_wape": None,
        "seasonal_naive_wape": None,
        "lightgbm_wape": None,
        "selected_model": "category_average"
    }

    if not records:
        empty_details["reason"] = "No sales history"
        return "category_average", empty_details

    all_weeks = sorted({sales.week_start for sales, category in records})

    if len(all_weeks) <= 8:
        empty_details["reason"] = "Insufficient history for 8-week holdout"
        return "category_average", empty_details

    holdout_weeks = set(all_weeks[-8:])

    training_records = [
        (sales, category)
        for sales, category in records
        if sales.week_start not in holdout_weeks
    ]

    holdout_records = [
        (sales, category)
        for sales, category in records
        if sales.week_start in holdout_weeks
    ]

    sales_lookup = {
        (sales.sku_id, sales.store_id, sales.week_start): float(sales.units)
        for sales, category in records
    }

    category_totals = defaultdict(float)
    category_counts = defaultdict(int)

    for sales, category in training_records:
        category_totals[category] += float(sales.units)
        category_counts[category] += 1

    category_averages = {
        category: category_totals[category] / category_counts[category]
        for category in category_totals
        if category_counts[category]
    }

    category_error = 0.0
    category_actual = 0.0
    category_records_compared = 0

    for sales, category in holdout_records:
        predicted = category_averages.get(category)
        if predicted is not None:
            category_error += abs(float(sales.units) - predicted)
            category_actual += float(sales.units)
            category_records_compared += 1

    category_wape = (
        category_error / category_actual * 100
        if category_actual > 0 else None
    )

    training_by_series = defaultdict(list)

    for sales, category in training_records:
        training_by_series[(sales.sku_id, sales.store_id)].append(sales)

    seasonal_ratios = {}

    for series_key, series_records in training_by_series.items():
        series_records.sort(key=lambda item: item.week_start)
        recent_four = series_records[-4:]

        if len(recent_four) < 4:
            seasonal_ratios[series_key] = 1.0
            continue

        recent_total = sum(float(item.units) for item in recent_four)
        previous_year_total = 0.0
        complete_previous_year = True

        for item in recent_four:
            previous_year_units = sales_lookup.get((
                item.sku_id,
                item.store_id,
                item.week_start - timedelta(weeks=52)
            ))

            if previous_year_units is None:
                complete_previous_year = False
                break

            previous_year_total += previous_year_units

        seasonal_ratios[series_key] = (
            recent_total / previous_year_total
            if complete_previous_year and previous_year_total > 0
            else 1.0
        )

    seasonal_error = 0.0
    seasonal_actual = 0.0
    seasonal_records_compared = 0

    for sales, category in holdout_records:
        previous_year_units = sales_lookup.get((
            sales.sku_id,
            sales.store_id,
            sales.week_start - timedelta(weeks=52)
        ))

        if previous_year_units is None:
            continue

        series_key = (sales.sku_id, sales.store_id)
        predicted = previous_year_units * seasonal_ratios.get(series_key, 1.0)
        actual = float(sales.units)

        seasonal_error += abs(actual - predicted)
        seasonal_actual += actual
        seasonal_records_compared += 1

    seasonal_wape = (
        seasonal_error / seasonal_actual * 100
        if seasonal_actual > 0 and seasonal_records_compared
        else None
    )

    lightgbm_wape = None
    lightgbm_records_compared = 0

    # Build a lookup containing training data only.
    # Holdout actuals must never be used as prediction features.
    training_sales_lookup = {
        (sales.sku_id, sales.store_id, sales.week_start): float(sales.units)
        for sales, category in training_records
    }

    try:
        lightgbm_model = _train_lightgbm_model(
            training_records,
            training_sales_lookup
        )

        if lightgbm_model is not None:
            lightgbm_error = 0.0
            lightgbm_actual = 0.0

            # Predict holdout weeks chronologically.
            # Each prediction becomes an input for later holdout weeks.
            validation_lookup = dict(training_sales_lookup)

            ordered_holdout_records = sorted(
                holdout_records,
                key=lambda item: (
                    item[0].week_start,
                    item[0].sku_id,
                    item[0].store_id
                )
            )

            for sales, category in ordered_holdout_records:
                features = _lightgbm_features(
                    sales.sku_id,
                    sales.store_id,
                    sales.week_start,
                    validation_lookup
                )

                predicted = max(
                    0.0,
                    float(lightgbm_model.predict(features)[0])
                )
                actual = float(sales.units)

                lightgbm_error += abs(actual - predicted)
                lightgbm_actual += actual
                lightgbm_records_compared += 1

                # Store the prediction, not the actual, for future features.
                validation_lookup[(
                    sales.sku_id,
                    sales.store_id,
                    sales.week_start
                )] = predicted

            if lightgbm_actual > 0 and lightgbm_records_compared:
                lightgbm_wape = lightgbm_error / lightgbm_actual * 100

    except Exception:
        logger.exception("LightGBM evaluation failed; using baseline model")

    baseline_candidates = {
        "category_average": category_wape,
        "seasonal_naive": seasonal_wape
    }

    available_baselines = {
        name: score
        for name, score in baseline_candidates.items()
        if score is not None
    }

    if available_baselines:
        selected_model = min(available_baselines, key=available_baselines.get)
    else:
        selected_model = "category_average"

    baseline_wape = (
        available_baselines[selected_model]
        if available_baselines else None
    )

    if (
        lightgbm_wape is not None
        and baseline_wape is not None
        and lightgbm_wape < baseline_wape
    ):
        selected_model = "lightgbm"

    details = {
        "holdout_weeks": 8,
        "training_weeks": len(all_weeks) - 8,
        "category_average_records_compared": category_records_compared,
        "category_average_wape": (
            round(category_wape, 2) if category_wape is not None else None
        ),
        "seasonal_naive_wape": (
            round(seasonal_wape, 2) if seasonal_wape is not None else None
        ),
        "lightgbm_wape": (
            round(lightgbm_wape, 2) if lightgbm_wape is not None else None
        ),
        "seasonal_records_compared": seasonal_records_compared,
        "lightgbm_records_compared": lightgbm_records_compared,
        "selected_model": selected_model
    }

    return selected_model, details


def _get_seasonal_scaling_ratio(history, sales_lookup):
    """Calculate the seasonal scaling ratio from the latest 4 weeks."""
    ordered_history = sorted(history, key=lambda item: item.week_start)
    recent_four = ordered_history[-4:]

    if len(recent_four) < 4:
        return 1.0

    recent_total = sum(float(item.units) for item in recent_four)
    previous_year_total = 0.0

    for item in recent_four:
        previous_year_units = sales_lookup.get((
            item.sku_id,
            item.store_id,
            item.week_start - timedelta(weeks=52)
        ))

        if previous_year_units is None:
            return 1.0

        previous_year_total += previous_year_units

    if previous_year_total <= 0:
        return 1.0

    return recent_total / previous_year_total


def generate_forecasts(horizon_weeks=8):
    if not isinstance(horizon_weeks, int) or not 1 <= horizon_weeks <= 8:
        raise ValueError("Forecast horizon must be between 1 and 8 weeks")

    run_id = str(uuid4())
    run_created_at = datetime.now(timezone.utc).replace(tzinfo=None)

    selected_model, evaluation = _evaluate_forecast_models()

    # R-07: record the model comparison and selection in application logs.
    logger.info(
        "R-07 model selection | run_id=%s | selected_model=%s | evaluation=%s",
        run_id,
        selected_model,
        evaluation
    )

    skus = SKU.query.all()
    stores = Store.query.all()

    today = datetime.today().date()
    current_week = today - timedelta(days=today.weekday())

    all_sales = SalesWeekly.query.all()
    sales_lookup = {
        (row.sku_id, row.store_id, row.week_start): float(row.units)
        for row in all_sales
    }

    category_models = {}

    if selected_model == "lightgbm":
        category_training = defaultdict(list)

        training_data = (
            db.session.query(SalesWeekly, SKU.category)
            .join(SKU, SalesWeekly.sku_id == SKU.sku_id)
            .order_by(SalesWeekly.week_start.asc())
            .all()
        )

        for sales, category in training_data:
            category_training[category].append((sales, category))

        for category, records in category_training.items():
            category_models[category] = _train_lightgbm_model(
                records, sales_lookup
            )

    total_forecasts = 0

    for sku in skus:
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
            sum(float(row.units) for row in category_sales)
            / len(category_sales)
        )

        for store in stores:
            history = (
                SalesWeekly.query
                .filter_by(
                    sku_id=sku.sku_id,
                    store_id=store.store_id
                )
                .order_by(SalesWeekly.week_start.asc())
                .all()
            )

            if not history:
                continue

            # Keep feature engineering available for downstream model work.
            sales_features = build_sales_features(history)

            is_provisional = len(history) < 8
            series_key = (sku.sku_id, store.store_id)
            seasonal_ratio = _get_seasonal_scaling_ratio(
                history,
                sales_lookup
            )

            for week_number in range(1, horizon_weeks + 1):
                forecast_week = current_week + timedelta(weeks=week_number)

                if is_provisional:
                    forecast_units = category_average * 0.8
                    model_name = "category_average"

                elif selected_model == "lightgbm":
                    category_model = category_models.get(sku.category)

                    if category_model is not None:
                        features = _lightgbm_features(
                            sku.sku_id,
                            store.store_id,
                            forecast_week,
                            sales_lookup
                        )
                        forecast_units = max(
                            0.0,
                            float(category_model.predict(features)[0])
                        )
                        model_name = "lightgbm"
                    else:
                        forecast_units = category_average
                        model_name = "category_average_fallback"

                elif selected_model == "seasonal_naive":
                    previous_year_units = sales_lookup.get((
                        sku.sku_id,
                        store.store_id,
                        forecast_week - timedelta(weeks=52)
                    ))

                    if previous_year_units is not None:
                        forecast_units = previous_year_units * seasonal_ratio
                        model_name = "seasonal_naive"
                    else:
                        forecast_units = category_average
                        model_name = "category_average_fallback"

                else:
                    forecast_units = category_average
                    model_name = "category_average"

                sales_lookup[(
                    sku.sku_id,
                    store.store_id,
                    forecast_week
                )] = forecast_units

                db.session.add(Forecast(
                    run_id=run_id,
                    sku_id=sku.sku_id,
                    store_id=store.store_id,
                    week_start=forecast_week,
                    model=model_name,
                    units=Decimal(str(round(forecast_units, 2))),
                    provisional=is_provisional,
                    created_at=run_created_at
                ))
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
    reorder_point = daily_demand * lead_time_days + safety_stock
    position = on_hand + on_order

    if position >= reorder_point:
        return None

    raw_order_qty = forecast_units_8w + safety_stock - position
    order_qty = max(
        moq,
        ceil(raw_order_qty / case_pack) * case_pack
    )

    order_value = order_qty * unit_cost
    status = "auto_approved" if order_value <= 50000 else "pending"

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

    return round((absolute_errors / total_actuals) * 100, 1)


def create_replenishment_recommendations(run_id, stock_inputs):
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
            not isfinite(value) or value < 0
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
