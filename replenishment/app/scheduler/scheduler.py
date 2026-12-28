
from apscheduler.schedulers.blocking import BlockingScheduler

from app.scheduler.jobs import (
    run_forecast_job,
    run_replenishment_job
)


def create_scheduler(app):
    scheduler = BlockingScheduler(
        timezone=app.config["TIMEZONE"]
    )

    scheduler.add_job(
        run_forecast_job,
        trigger="cron",
        day_of_week="sun",
        hour=2,
        minute=0,
        args=[app],
        id="weekly_forecast",
        name="Weekly forecast and model retraining",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=3600
    )

    scheduler.add_job(
        run_replenishment_job,
        trigger="cron",
        hour=6,
        minute=0,
        args=[app],
        id="daily_replenishment",
        name="Daily replenishment generation",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=3600
    )

    return scheduler
