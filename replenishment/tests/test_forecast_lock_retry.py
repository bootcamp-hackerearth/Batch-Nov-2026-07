import pytest

from sqlalchemy.exc import OperationalError

from app.extensions import db
from app.db_models import ForecastRun

from app.forecasting import engine


def make_database_error(code):

    return OperationalError(
        "UPDATE forecast_run",
        {},
        Exception(code, "Simulated database error")
    )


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


@pytest.mark.parametrize(
    "code",
    [1205, 1213]
)
def test_retryable_lock_error(code):

    assert engine.is_retryable_lock_error(
        make_database_error(code)
    )


def test_non_retryable_error():

    assert not engine.is_retryable_lock_error(
        make_database_error(1064)
    )


def test_claim_retries_after_deadlock(
    queued_run, monkeypatch
):

    original_execute = db.session.execute

    attempts = []

    def execute_with_deadlock(*args, **kwargs):

        attempts.append(1)

        if len(attempts) == 1:
            raise make_database_error(1213)

        return original_execute(*args, **kwargs)

    monkeypatch.setattr(
        db.session,
        "execute",
        execute_with_deadlock
    )

    monkeypatch.setattr(
        engine,
        "sleep",
        lambda seconds: None
    )

    result = engine.claim_queued_run()

    assert result == queued_run
    assert len(attempts) == 2

    run = db.session.get(
        ForecastRun,
        queued_run
    )

    assert run.status == "running"


def test_retry_limit(
    queued_run, monkeypatch
):

    attempts = []

    def failing_execute(*args, **kwargs):

        attempts.append(1)

        raise make_database_error(1213)

    monkeypatch.setattr(
        db.session,
        "execute",
        failing_execute
    )

    monkeypatch.setattr(
        engine,
        "sleep",
        lambda seconds: None
    )

    with pytest.raises(OperationalError):
        engine.claim_queued_run()

    assert len(attempts) == 3


def test_non_retryable_error_not_retried(
    queued_run, monkeypatch
):

    attempts = []

    def failing_execute(*args, **kwargs):

        attempts.append(1)

        raise make_database_error(1064)

    monkeypatch.setattr(
        db.session,
        "execute",
        failing_execute
    )

    with pytest.raises(OperationalError):
        engine.claim_queued_run()

    assert len(attempts) == 1