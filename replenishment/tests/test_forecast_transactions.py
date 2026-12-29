import pytest

from app.extensions import db
from app.db_models import ForecastRun

from app.forecasting import engine


@pytest.fixture
def queued_run(app):

    run = ForecastRun(
        horizon_weeks=8,
        status="queued",
        active_slot=1
    )

    db.session.add(run)
    db.session.commit()

    return run.run_id


def test_claim_queued_run(queued_run):

    result = engine.claim_queued_run()

    assert result == queued_run

    db.session.expire_all()

    run = db.session.get(
        ForecastRun,
        queued_run
    )

    assert run.status == "running"
    assert run.active_slot == 1


def test_claim_only_once(queued_run):

    assert engine.claim_queued_run() == queued_run

    assert engine.claim_queued_run() is None


def test_running_status_survives_rollback(
    queued_run
):

    engine.claim_queued_run()

    db.session.rollback()
    db.session.expire_all()

    run = db.session.get(
        ForecastRun,
        queued_run
    )

    assert run.status == "running"
    assert run.active_slot == 1


def test_processing_success(
    queued_run, monkeypatch
):

    monkeypatch.setattr(
        engine,
        "generate_forecasts",
        lambda run: 960
    )

    result = engine.process_queued_run()

    assert result["run_id"] == queued_run
    assert result["status"] == "completed"
    assert result["records_created"] == 960

    run = db.session.get(
        ForecastRun,
        queued_run
    )

    assert run.status == "completed"
    assert run.active_slot is None


def test_processing_failure(
    queued_run, monkeypatch
):

    def failing_generation(run):
        raise ValueError(
            "Simulated forecasting failure"
        )

    monkeypatch.setattr(
        engine,
        "generate_forecasts",
        failing_generation
    )

    with pytest.raises(
        ValueError,
        match="Simulated forecasting failure"
    ):
        engine.process_queued_run()

    run = db.session.get(
        ForecastRun,
        queued_run
    )

    assert run.status == "failed"
    assert run.active_slot is None

    assert engine.process_queued_run() is None


def test_zero_forecast_records(
    queued_run, monkeypatch
):

    monkeypatch.setattr(
        engine,
        "generate_forecasts",
        lambda run: 0
    )

    with pytest.raises(
        ValueError,
        match="No sales history available"
    ):
        engine.process_queued_run()

    run = db.session.get(
        ForecastRun,
        queued_run
    )

    assert run.status == "failed"
    assert run.active_slot is None


def test_no_queued_run(app):

    assert engine.process_queued_run() is None


def test_failed_run_not_reclaimed(queued_run):

    engine.claim_queued_run()

    engine.mark_run_failed(queued_run)

    assert engine.claim_queued_run() is None

    run = db.session.get(
        ForecastRun,
        queued_run
    )

    assert run.status == "failed"
    assert run.active_slot is None