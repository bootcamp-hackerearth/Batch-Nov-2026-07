"""F-10: scheduled jobs.

Run:       python -m app.jobs.scheduler
Run once:  python -m app.jobs.scheduler --once forecast   (or: recommend)
"""
import argparse
import logging
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler
from sqlalchemy import select

from app import create_app
from app.db.models import ForecastRun
from app.extensions import database
from app.services.forecast_service import load_uplifts, start_forecast_run
from app.services.recommendation_service import generate_recommendations

logger = logging.getLogger("jobs")
TIMEZONE = "Asia/Kolkata"


def weekly_forecast(app):
    with app.app_context():
        logger.info("weekly forecast job started")
        try:
            run = start_forecast_run(8)
            if run is None:
                logger.warning("skipped: another forecast run is in progress")
            else:
                logger.info("weekly forecast job completed, run %s", run.run_id)
        except Exception:
            logger.exception("weekly forecast job failed")


def daily_recommendations(app):
    with app.app_context():
        logger.info("daily recommendation job started")
        try:
            run = database.session.execute(
                select(ForecastRun).where(ForecastRun.status == "completed")
                .order_by(ForecastRun.created_at.desc()).limit(1)
            ).scalar_one_or_none()
            if run is None:
                logger.warning("skipped: no completed forecast run")
                return
            created = generate_recommendations(run, load_uplifts(run.run_id))
            logger.info("daily recommendation job completed, %s created", created)
        except Exception:
            database.session.rollback()
            logger.exception("daily recommendation job failed")


def build_scheduler(app):
    scheduler = BlockingScheduler(timezone=TIMEZONE)
    options = {"args": [app], "coalesce": True, "misfire_grace_time": 3600}
    scheduler.add_job(weekly_forecast, "cron", day_of_week="sun", hour=2,
                      id="weekly_forecast", **options)
    scheduler.add_job(daily_recommendations, "cron", hour=6,
                      id="daily_recommendations", **options)
    return scheduler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", choices=["forecast", "recommend"])
    args = parser.parse_args()

    app = create_app()
    Path("logs").mkdir(exist_ok=True)
    handler = logging.FileHandler("logs/jobs.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    logging.getLogger().addHandler(handler)

    if args.once:
        (weekly_forecast if args.once == "forecast" else daily_recommendations)(app)
    else:
        logger.info("scheduler started (%s)", TIMEZONE)
        build_scheduler(app).start()


if __name__ == "__main__":
    main()
