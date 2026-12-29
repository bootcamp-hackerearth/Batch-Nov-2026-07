from time import sleep
from pathlib import Path
from shutil import rmtree
from flask import current_app

from sqlalchemy import insert, update
from sqlalchemy.exc import OperationalError

from app.extensions import db
from app.db_models import Forecast, ForecastRun

from app.forecasting.features import load_weekly_sales

from app.forecasting.lightgbm_model import (
    load_categories,
    load_calendar
)

from app.forecasting.selection import (
    generate_selected_forecasts
)

from app.accuracy.storage import save_evaluation

from app.accuracy.comparison import save_comparison


MAX_LOCK_ATTEMPTS = 3

RETRYABLE_MYSQL_ERRORS = {
    1205,  # Lock wait timeout
    1213   # Deadlock
}


def is_retryable_lock_error(error):

    args = getattr(error.orig, "args", ())

    return bool(
        args
        and args[0] in RETRYABLE_MYSQL_ERRORS
    )


def artifact_directory(run_id):
    root = current_app.config.get("FORECAST_MODEL_DIR") or (
        Path(current_app.instance_path) / "forecast_models"
    )
    # Run IDs are generated UUIDs by this application.
    return Path(root) / run_id


def generate_forecasts(run):

    history = load_weekly_sales()

    categories = load_categories()
    promotions, holidays = load_calendar()

    forecasts, evaluation, comparison = (
        generate_selected_forecasts(
            history,
            categories,
            promotions,
            holidays,
            run.horizon_weeks,
            include_comparison=True,
            model_directory=artifact_directory(run.run_id)
        )
    )

    records = []

    for row in forecasts.itertuples(index=False):
        records.append({
            "run_id": run.run_id,
            "sku_id": row.sku_id,
            "store_id": row.store_id,
            "week_start": row.week_start.date(),
            "model": row.model,
            "units": float(row.units),
            "provisional": bool(row.provisional),
            "explanation": row.explanation
        })

    if records:
        db.session.execute(
            insert(Forecast),
            records
        )

    save_evaluation(
        run.run_id,
        evaluation,
        history
    )

    save_comparison(
        run.run_id,
        comparison,
        evaluation
    )

    return len(records)


def claim_queued_run():

    for attempt in range(MAX_LOCK_ATTEMPTS):

        try:
            candidate = db.session.query(
                ForecastRun.run_id
            ).filter_by(
                status="queued",
                active_slot=1
            ).first()

            if candidate is None:
                db.session.rollback()
                return None

            run_id = candidate.run_id

            # End the preliminary read transaction.
            db.session.rollback()

            # Atomically claim only a queued run.
            statement = (
                update(ForecastRun)
                .where(
                    ForecastRun.run_id == run_id,
                    ForecastRun.status == "queued",
                    ForecastRun.active_slot == 1
                )
                .values(status="running")
                .execution_options(
                    synchronize_session=False
                )
            )

            result = db.session.execute(statement)

            if result.rowcount != 1:
                db.session.rollback()
                return None

            db.session.commit()

            return run_id

        except OperationalError as error:

            db.session.rollback()

            if (
                not is_retryable_lock_error(error)
                or attempt == MAX_LOCK_ATTEMPTS - 1
            ):
                raise

            sleep(0.1 * (2 ** attempt))

        except Exception:

            db.session.rollback()
            raise

    return None


def mark_run_failed(run_id):

    for attempt in range(MAX_LOCK_ATTEMPTS):

        try:
            statement = (
                update(ForecastRun)
                .where(
                    ForecastRun.run_id == run_id,
                    ForecastRun.status == "running",
                    ForecastRun.active_slot == 1
                )
                .values(
                    status="failed",
                    active_slot=None
                )
                .execution_options(
                    synchronize_session=False
                )
            )

            db.session.execute(statement)

            db.session.commit()

            return

        except OperationalError as error:

            db.session.rollback()

            if (
                not is_retryable_lock_error(error)
                or attempt == MAX_LOCK_ATTEMPTS - 1
            ):
                raise

            sleep(0.1 * (2 ** attempt))

        except Exception:

            db.session.rollback()
            raise


def process_queued_run():

    run_id = claim_queued_run()

    if run_id is None:
        return None

    try:
        run = ForecastRun.query.filter_by(
            run_id=run_id,
            status="running",
            active_slot=1
        ).with_for_update().first()

        if run is None:
            raise RuntimeError(
                "Claimed forecast run unavailable"
            )

        records_created = generate_forecasts(run)

        if records_created == 0:
            raise ValueError(
                "No sales history available"
            )

        run.status = "completed"
        run.active_slot = None

        db.session.commit()

        return {
            "run_id": run_id,
            "status": "completed",
            "records_created": records_created
        }

    except Exception:

        db.session.rollback()

        rmtree(artifact_directory(run_id), ignore_errors=True)
        mark_run_failed(run_id)

        raise