
from collections import defaultdict
from datetime import timedelta
from types import SimpleNamespace

from flask import current_app

from app.extensions import db
from app.models import Forecast, ForecastRun, SalesWeekly, SKU

from app.features.feature_generator import generate_features
from app.forecasting.baseline import calculate_baseline_forecast
from app.services.inventory import calculate_provisional_forecast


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

        # Find the latest available sales week
        latest_week = max(
            record.week_start for record in sales_records
        )

        first_forecast_week = latest_week + timedelta(weeks=1)

        minimum_history = current_app.config["MIN_HISTORY_WEEKS"]

        # Map each SKU to its category
        sku_categories = {
            sku.sku_id: sku.category
            for sku in SKU.query.all()
        }

        grouped_sales = defaultdict(list)
        category_sales = defaultdict(list)

        for record in sales_records:
            key = (record.sku_id, record.store_id)

            grouped_sales[key].append(record)

            category = sku_categories[record.sku_id]

            category_sales[category].append(
                float(record.units)
            )

        # Calculate category-level weekly averages
        category_averages = {
            category: sum(values) / len(values)
            for category, values in category_sales.items()
        }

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

            # Keep actual history separate from stored forecasts
            forecast_history = [
                SimpleNamespace(
                    week_start=record.week_start,
                    units=float(record.units)
                )
                for record in records
            ]

            for offset in range(run.horizon_weeks):

                target_week = (
                    first_forecast_week
                    + timedelta(weeks=offset)
                )

                if provisional:
                    predicted_units = provisional_units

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
                    model="baseline",
                    units=predicted_units,
                    provisional=provisional
                )

                db.session.add(forecast)

                # Allow later forecast weeks to use earlier predictions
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

        failed_run = db.session.get(ForecastRun, run_id)

        if failed_run is not None:
            failed_run.status = "failed"
            db.session.commit()

        raise
