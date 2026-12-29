import pytest

from app.extensions import db
from app.db_models import ForecastRun

from scripts.recover_forecast import (
    recover_forecast
)


@pytest.fixture
def running_run(app):

    run = ForecastRun(
        horizon_weeks=8,
        status="running",
        active_slot=1
    )

    db.session.add(run)
    db.session.commit()

    return run.run_id


def test_recover_running_forecast(running_run):

    result = recover_forecast(running_run)

    assert result["recovered"] is True
    assert result["status"] == "failed"

    run = db.session.get(
        ForecastRun,
        running_run
    )

    assert run.status == "failed"
    assert run.active_slot is None


def test_repeated_recovery(running_run):

    recover_forecast(running_run)

    result = recover_forecast(running_run)

    assert result["recovered"] is False


def test_unknown_run(app):

    result = recover_forecast("unknown")

    assert result["recovered"] is False


@pytest.mark.parametrize(
    "status",
    ["queued", "completed", "failed"]
)
def test_non_running_run_not_recovered(
    app, status
):

    run = ForecastRun(
        horizon_weeks=8,
        status="queued",
        active_slot=1
    )

    db.session.add(run)
    db.session.flush()

    run.status = status

    if status in ("completed", "failed"):
        run.active_slot = None

    db.session.commit()

    run_id = run.run_id

    result = recover_forecast(run_id)

    assert result["recovered"] is False

    run = db.session.get(
        ForecastRun,
        run_id
    )

    assert run.status == status


def test_new_run_after_recovery(running_run):

    recover_forecast(running_run)

    new_run = ForecastRun(
        horizon_weeks=8,
        status="queued",
        active_slot=1
    )

    db.session.add(new_run)
    db.session.commit()

    assert new_run.status == "queued"
    assert new_run.active_slot == 1