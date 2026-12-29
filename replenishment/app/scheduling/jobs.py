import logging

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.db_models import ForecastRun

from app.forecasting.engine import process_queued_run
from app.replenish.generator import generate_recommendations
from app.approval.audit import audit_automatic_approvals


logger = logging.getLogger(__name__)


def process_forecast_queue(app):
    with app.app_context():
        try:
            queued = db.session.query(
                ForecastRun.run_id
            ).filter_by(
                status="queued",
                active_slot=1
            ).first()

            # Release the initial read transaction.
            db.session.rollback()

            if queued is None:
                return None

            result = process_queued_run()

            if result is not None:
                logger.info(
                    "Queued forecast completed: %s",
                    result
                )

            return result

        except Exception:
            db.session.rollback()

            logger.exception(
                "Forecast queue processing failed"
            )

            raise


def forecast_job(app):
    with app.app_context():
        try:
            active = ForecastRun.query.filter_by(
                active_slot=1
            ).first()

            if active is None:
                run = ForecastRun(
                    horizon_weeks=8,
                    status="queued",
                    active_slot=1
                )

                db.session.add(run)

                try:
                    db.session.commit()

                except IntegrityError:
                    db.session.rollback()

            result = process_queued_run()

            logger.info(
                "Forecast job result: %s",
                result
            )

            return result

        except Exception:
            db.session.rollback()

            logger.exception("Forecast job failed")

            raise


def replenishment_job(app):
    with app.app_context():
        try:
            result = generate_recommendations()

            audits = audit_automatic_approvals()

            logger.info(
                "Replenishment result: %s",
                result
            )

            logger.info(
                "Automatic approval audits: %s",
                audits
            )

            return result

        except Exception:
            db.session.rollback()

            logger.exception(
                "Replenishment job failed"
            )

            raise


def build_scheduler(app):
    scheduler = BackgroundScheduler(
        timezone=app.config["TIMEZONE"],
        job_defaults={
            "coalesce": True,
            "max_instances": 1,
            "misfire_grace_time": 3600
        }
    )

    scheduler.add_job(
        forecast_job,
        trigger="cron",
        day_of_week="sun",
        hour=2,
        minute=0,
        args=[app],
        id="weekly_forecast",
        name="Weekly model retraining",
        replace_existing=True
    )

    scheduler.add_job(
        replenishment_job,
        trigger="cron",
        hour=6,
        minute=0,
        args=[app],
        id="daily_replenishment",
        name="Daily replenishment",
        replace_existing=True
    )

    scheduler.add_job(
        process_forecast_queue,
        trigger="interval",
        seconds=2,
        args=[app],
        id="forecast_queue",
        name="Forecast request processor",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=5
    )

    return scheduler