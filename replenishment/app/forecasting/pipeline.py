
from collections import defaultdict
from datetime import timedelta
from types import SimpleNamespace

from flask import current_app

from app.extensions import db
from app.models import Forecast, ForecastRun, SalesWeekly, SKU
from app.models.promotion import Promotion
from app.models.holiday import Holiday

from app.features.feature_generator import generate_features
from app.forecasting.baseline import calculate_baseline_forecast
from app.services.inventory import calculate_provisional_forecast

from app.forecasting.ml_model import (
    train_category_model,
    predict_future_weeks,
    TRAINING_WEEKS,
    HOLDOUT_WEEKS
)


def execute_forecast_run(run_id):

    run = db.session.get(ForecastRun, run_id)

    if run is None:
        raise ValueError("Forecast run not found")

    if run.status != "queued":
        raise ValueError("Forecast run is not queued")

    try:

        run.status = "running"
        db.session.commit()

        sales_records = SalesWeekly.query.order_by(
            SalesWeekly.week_start
        ).all()

        if not sales_records:
            raise ValueError("No sales history available")

        # Generate historical features
        generate_features()

        latest_week = max(
            record.week_start for record in sales_records
        )

        first_forecast_week = latest_week + timedelta(
            weeks=1
        )

        minimum_history = current_app.config[
            "MIN_HISTORY_WEEKS"
        ]

        sku_categories = {
            sku.sku_id: sku.category
            for sku in SKU.query.all()
        }

        grouped_sales = defaultdict(list)
        category_sales = defaultdict(list)
        category_weeks = defaultdict(set)

        for record in sales_records:

            key = (record.sku_id, record.store_id)

            grouped_sales[key].append(record)

            category = sku_categories[record.sku_id]

            category_sales[category].append(
                float(record.units)
            )

            category_weeks[category].add(
                record.week_start
            )

        # Calculate category-level weekly averages
        category_averages = {
            category: sum(values) / len(values)
            for category, values in category_sales.items()
        }

        # Train and evaluate category-level ML models
        accepted_models = {}

        required_weeks = TRAINING_WEEKS + HOLDOUT_WEEKS

        for category in category_sales:

            if len(category_weeks[category]) < required_weeks:

                current_app.logger.info(
                    "Using baseline for %s: insufficient training history",
                    category
                )

                continue

            try:

                # Associate model artifacts with the current run
                model, metadata = train_category_model(
                    category,
                    run_id=run_id
                )

                if metadata["accepted"]:

                    accepted_models[category] = model

                current_app.logger.info(
                    "Category: %s, Baseline WAPE: %s, "
                    "Model WAPE: %s, Selected model: %s",
                    category,
                    metadata["baseline_wape"],
                    metadata["model_wape"],
                    metadata["selected_model"]
                )

            except ValueError as error:

                current_app.logger.warning(
                    "Using baseline for %s: %s",
                    category,
                    str(error)
                )

        promotions = Promotion.query.all()
        holidays = Holiday.query.all()

        forecast_count = 0

        for (sku_id, store_id), records in grouped_sales.items():

            category = sku_categories[sku_id]

            history_weeks = len({
                record.week_start for record in records
            })

            category_average = category_averages[category]

            provisional_units, provisional = (
                calculate_provisional_forecast(
                    category_average,
                    history_weeks,
                    minimum_history
                )
            )

            forecast_history = [
                SimpleNamespace(
                    week_start=record.week_start,
                    units=float(record.units)
                )
                for record in records
            ]

            selected_model = "baseline"
            ml_predictions = {}

            # Use ML only if accepted and not provisional
            if (
                not provisional
                and category in accepted_models
            ):

                selected_model = "lightgbm"

                ml_predictions = predict_future_weeks(
                    model=accepted_models[category],
                    sku_id=sku_id,
                    store_id=store_id,
                    historical_sales=forecast_history,
                    first_week=first_forecast_week,
                    horizon_weeks=run.horizon_weeks,
                    promotions=promotions,
                    holidays=holidays
                )

            for offset in range(run.horizon_weeks):

                target_week = (
                    first_forecast_week
                    + timedelta(weeks=offset)
                )

                if provisional:

                    predicted_units = provisional_units

                elif selected_model == "lightgbm":

                    predicted_units = ml_predictions[
                        target_week
                    ]

                else:

                    predicted_units = calculate_baseline_forecast(
                        forecast_history,
                        target_week
                    )

                predicted_units = round(
                    max(0, predicted_units),
                    2
                )

                forecast = Forecast(
                    run_id=run_id,
                    sku_id=sku_id,
                    store_id=store_id,
                    week_start=target_week,
                    model=selected_model,
                    units=predicted_units,
                    provisional=provisional
                )

                db.session.add(forecast)

                forecast_history.append(
                    SimpleNamespace(
                        week_start=target_week,
                        units=predicted_units
                    )
                )

                forecast_count += 1

        run.status = "completed"

        db.session.commit()

        return forecast_count

    except Exception:

        db.session.rollback()

        failed_run = db.session.get(
            ForecastRun,
            run_id
        )

        if failed_run is not None:

            failed_run.status = "failed"

            db.session.commit()

        raise
