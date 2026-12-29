from app.extensions import db
from app.db_models import ForecastRun

from app.scheduling.jobs import (
    build_scheduler,
    process_forecast_queue
)


def test_queue_job_registered(app):
    scheduler = build_scheduler(app)

    job = scheduler.get_job("forecast_queue")

    assert job is not None
    assert job.max_instances == 1
    assert job.coalesce is True


def test_queue_interval(app):
    scheduler = build_scheduler(app)

    job = scheduler.get_job("forecast_queue")

    assert job.trigger.interval.total_seconds() == 2


def test_empty_queue(app, monkeypatch):
    def unexpected_processing():
        raise AssertionError(
            "Empty queue should not be processed"
        )

    monkeypatch.setattr(
        "app.scheduling.jobs.process_queued_run",
        unexpected_processing
    )

    assert process_forecast_queue(app) is None
    assert ForecastRun.query.count() == 0


def test_queued_request_processing(app, monkeypatch):
    run = ForecastRun(
        horizon_weeks=8,
        status="queued",
        active_slot=1
    )

    db.session.add(run)
    db.session.commit()

    run_id = run.run_id

    def fake_processing():
        return {
            "run_id": run_id,
            "status": "completed",
            "records_created": 960
        }

    monkeypatch.setattr(
        "app.scheduling.jobs.process_queued_run",
        fake_processing
    )

    result = process_forecast_queue(app)

    assert result["run_id"] == run_id
    assert result["status"] == "completed"


def test_queue_does_not_create_runs(app):
    process_forecast_queue(app)
    process_forecast_queue(app)

    assert ForecastRun.query.count() == 0


def test_running_request_not_processed(
    app, monkeypatch
):
    run = ForecastRun(
        horizon_weeks=8,
        status="running",
        active_slot=1
    )

    db.session.add(run)
    db.session.commit()

    def unexpected_processing():
        raise AssertionError(
            "Running request must not be processed"
        )

    monkeypatch.setattr(
        "app.scheduling.jobs.process_queued_run",
        unexpected_processing
    )

    assert process_forecast_queue(app) is None