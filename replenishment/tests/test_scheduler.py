from flask import Flask

from app.scheduling.jobs import build_scheduler


def create_scheduler():
    app = Flask(__name__)
    app.config["TIMEZONE"] = "Asia/Kolkata"

    return build_scheduler(app)


def test_scheduler_jobs():
    scheduler = create_scheduler()

    jobs = scheduler.get_jobs()

    assert len(jobs) == 3

    assert {job.id for job in jobs} == {
        "weekly_forecast",
        "daily_replenishment",
        "forecast_queue"
    }


def test_weekly_forecast_job():
    scheduler = create_scheduler()

    job = scheduler.get_job("weekly_forecast")

    assert job is not None
    assert "sun" in str(job.trigger)
    assert "hour='2'" in str(job.trigger)


def test_daily_replenishment_job():
    scheduler = create_scheduler()

    job = scheduler.get_job("daily_replenishment")

    assert job is not None
    assert "hour='6'" in str(job.trigger)


def test_scheduler_timezone():
    scheduler = create_scheduler()

    assert str(scheduler.timezone) == "Asia/Kolkata"