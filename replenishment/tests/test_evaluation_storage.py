import pandas as pd
import pytest

from app.extensions import db

from app.db_models import (
    ForecastRun,
    ForecastEvaluation
)

from app.accuracy.storage import (
    save_evaluation,
    get_saved_evaluation,
    get_latest_completed_run
)


@pytest.fixture
def evaluation_data(app):
    run = ForecastRun(
        status="queued",
        horizon_weeks=8,
        active_slot=1
    )

    db.session.add(run)
    db.session.flush()

    run.status = "completed"
    run.active_slot = None

    db.session.commit()

    evaluation = pd.DataFrame([{
        "category": "Snacks",
        "records": 96,
        "baseline_wape": 12.57,
        "model_wape": 5.44,
        "improvement_pct": 56.73,
        "selected_model": "lightgbm"
    }])

    history = pd.DataFrame({
        "week_start": pd.date_range(
            end="2026-12-21",
            periods=164,
            freq="W-MON"
        )
    })

    return run, evaluation, history


def test_save_evaluation(evaluation_data):
    run, evaluation, history = evaluation_data

    count = save_evaluation(
        run.run_id, evaluation, history
    )

    db.session.commit()

    assert count == 1
    assert ForecastEvaluation.query.count() == 1


def test_saved_values(evaluation_data):
    run, evaluation, history = evaluation_data

    save_evaluation(
        run.run_id, evaluation, history
    )

    db.session.commit()

    row = get_saved_evaluation(run.run_id)[0]

    assert row.baseline_wape == pytest.approx(12.57)
    assert row.model_wape == pytest.approx(5.44)
    assert row.selected_model == "lightgbm"


def test_category_filter(evaluation_data):
    run, evaluation, history = evaluation_data

    save_evaluation(
        run.run_id, evaluation, history
    )

    db.session.commit()

    assert len(
        get_saved_evaluation(run.run_id, "Snacks")
    ) == 1

    assert get_saved_evaluation(
        run.run_id, "Unknown"
    ) == []


def test_holdout_dates(evaluation_data):
    run, evaluation, history = evaluation_data

    save_evaluation(
        run.run_id, evaluation, history
    )

    db.session.commit()

    row = get_saved_evaluation(run.run_id)[0]

    assert row.holdout_start.isoformat() == "2026-11-02"
    assert row.holdout_end.isoformat() == "2026-12-21"


def test_empty_evaluation(evaluation_data):
    run, _, history = evaluation_data

    assert save_evaluation(
        run.run_id,
        pd.DataFrame(),
        history
    ) == 0


def test_transaction_rollback(evaluation_data):
    run, evaluation, history = evaluation_data

    save_evaluation(
        run.run_id, evaluation, history
    )

    db.session.rollback()

    assert ForecastEvaluation.query.count() == 0


def test_latest_completed_run(evaluation_data):
    run, _, _ = evaluation_data

    assert get_latest_completed_run().run_id == run.run_id


def test_stored_accuracy_api(client, evaluation_data):
    run, evaluation, history = evaluation_data

    save_evaluation(
        run.run_id, evaluation, history
    )

    db.session.commit()

    response = client.get(
        "/api/v1/accuracy?category=Snacks"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["baseline_wape"] == 12.6
    assert data["model_wape"] == 5.4
    assert data["accepted"] is True


def test_holdout_api(client, evaluation_data):
    run, evaluation, history = evaluation_data

    save_evaluation(
        run.run_id, evaluation, history
    )

    db.session.commit()

    response = client.get(
        "/api/v1/accuracy/holdout"
    )

    assert response.status_code == 200
    assert len(response.get_json()["categories"]) == 1


def test_undefined_wape(evaluation_data):
    run, evaluation, history = evaluation_data

    evaluation["baseline_wape"] = None
    evaluation["model_wape"] = None
    evaluation["improvement_pct"] = None
    evaluation["selected_model"] = "seasonal_naive"

    save_evaluation(
        run.run_id, evaluation, history
    )

    db.session.commit()

    row = get_saved_evaluation(run.run_id)[0]

    assert row.baseline_wape is None
    assert row.model_wape is None