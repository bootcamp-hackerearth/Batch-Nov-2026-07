"""Tests for the ForecastRun model."""

from app.db.models import ForecastRun


def test_forecast_run_creation(sqlite_session):
    """A forecast run should be created with the default status."""

    run = ForecastRun(horizon_weeks=8)

    sqlite_session.add(run)
    sqlite_session.commit()

    saved_run = sqlite_session.get(ForecastRun, run.run_id)

    assert saved_run is not None
    assert saved_run.horizon_weeks == 8
    assert saved_run.status == "queued"
    assert saved_run.run_id is not None
    assert saved_run.created_at is not None


def test_forecast_run_custom_status(sqlite_session):
    """A forecast run should accept an explicitly provided status."""

    run = ForecastRun(
        horizon_weeks=8,
        status="running",
    )

    sqlite_session.add(run)
    sqlite_session.commit()

    saved_run = sqlite_session.get(ForecastRun, run.run_id)

    assert saved_run is not None
    assert saved_run.status == "running"