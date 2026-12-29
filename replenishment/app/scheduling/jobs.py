import logging
from datetime import datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import func

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.db_models import ForecastRun, SalesDaily

from app.forecasting.engine import process_queued_run
from app.replenish.generator import generate_recommendations
from app.approval.audit import audit_automatic_approvals
from app.accuracy.storage import get_latest_completed_run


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


def replenishment_job(app, require_fresh_sales=False):
    with app.app_context():
        try:
            if require_fresh_sales:
                now = datetime.now(ZoneInfo(app.config["TIMEZONE"]))
                expected = now.date() - timedelta(days=1)
                last_sale = db.session.query(func.max(SalesDaily.sale_date)).scalar()
                if last_sale is None or last_sale < expected:
                    logger.warning("Replenishment skipped: previous-day sales not imported")
                    db.session.rollback()
                    return None

                if ForecastRun.query.filter_by(active_slot=1).first():
                    logger.warning("Replenishment skipped: forecast run in progress")
                    db.session.rollback()
                    return None

                sunday = now.date() - timedelta(days=(now.weekday() + 1) % 7)
                required_run = datetime.combine(sunday, time(2), tzinfo=now.tzinfo)
                # At times before Sunday 02:00, the previous cycle is still current.
                if now < required_run:
                    required_run -= timedelta(days=7)
                latest = get_latest_completed_run()
                if latest is None or latest.created_at.replace(tzinfo=timezone.utc) < required_run:
                    logger.warning("Replenishment skipped: current weekly forecast unavailable")
                    db.session.rollback()
                    return None

                # Do not carry a stale read transaction into inventory locking.
                db.session.rollback()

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
        args=[app, True],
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