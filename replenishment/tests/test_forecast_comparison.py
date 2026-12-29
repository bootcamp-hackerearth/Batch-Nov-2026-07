from datetime import date

import pandas as pd
import pytest

from app.extensions import db

from app.db_models import (
    SKU,
    Store,
    ForecastRun,
    Forecast,
    ForecastComparison
)

from app.accuracy.comparison import (
    save_comparison,
    get_comparison
)


@pytest.fixture
def comparison_data(app):

    sku = SKU(
        sku_id="P001",
        product_name="Test Rice",
        category="Grocery",
        case_pack=12,
        moq=24,
        lead_time_days=7,
        unit_cost=50
    )

    store = Store(
        store_id="S001",
        format="standard",
        region="Chennai"
    )

    run = ForecastRun(
        horizon_weeks=8,
        status="queued",
        active_slot=1
    )

    db.session.add_all([sku, store, run])
    db.session.flush()

    run.status = "completed"
    run.active_slot = None

    forecast = Forecast(
        run_id=run.run_id,
        sku_id="P001",
        store_id="S001",
        week_start=date(2026, 12, 28),
        model="lgbm_v1",
        units=110,
        provisional=False
    )

    db.session.add(forecast)
    db.session.commit()

    comparison = pd.DataFrame([{
        "sku_id": "P001",
        "store_id": "S001",
        "category": "Grocery",
        "week_start": pd.Timestamp("2026-12-21"),
        "actual_units": 100,
        "baseline_units": 120,
        "model_units": 105
    }])

    evaluation = pd.DataFrame([{
        "category": "Grocery",
        "selected_model": "lightgbm"
    }])

    return run.run_id, comparison, evaluation


def persist(data):
    run_id, comparison, evaluation = data

    count = save_comparison(
        run_id,
        comparison,
        evaluation
    )

    db.session.commit()

    return count


def test_save_comparison(comparison_data):
    assert persist(comparison_data) == 1
    assert ForecastComparison.query.count() == 1


def test_comparison_values(comparison_data):
    persist(comparison_data)

    row = ForecastComparison.query.one()

    assert float(row.actual_units) == 100
    assert float(row.baseline_units) == 120
    assert float(row.model_units) == 105


def test_selected_model_error(comparison_data):
    persist(comparison_data)

    row = ForecastComparison.query.one().to_dict()

    assert row["selected_units"] == 105
    assert row["absolute_error"] == 5
    assert row["error_pct"] == 5


def test_baseline_selection(comparison_data):
    run_id, comparison, evaluation = comparison_data

    evaluation.loc[
        0, "selected_model"
    ] = "seasonal_naive"

    persist((run_id, comparison, evaluation))

    row = ForecastComparison.query.one().to_dict()

    assert row["selected_units"] == 120
    assert row["absolute_error"] == 20


def test_zero_actual_demand(comparison_data):
    run_id, comparison, evaluation = comparison_data

    comparison.loc[0, "actual_units"] = 0

    persist((run_id, comparison, evaluation))

    row = ForecastComparison.query.one().to_dict()

    assert row["error_pct"] is None
    assert row["absolute_error"] == 105


def test_empty_comparison(comparison_data):
    run_id, _, evaluation = comparison_data

    count = save_comparison(
        run_id,
        pd.DataFrame(),
        evaluation
    )

    assert count == 0


def test_comparison_rollback(comparison_data):
    run_id, comparison, evaluation = comparison_data

    save_comparison(
        run_id,
        comparison,
        evaluation
    )

    db.session.rollback()

    assert ForecastComparison.query.count() == 0


def test_comparison_filter(comparison_data):
    persist(comparison_data)

    run_id = comparison_data[0]

    rows = get_comparison(
        run_id, "P001", "S001"
    )

    assert len(rows) == 1

    assert get_comparison(
        run_id, "P999", "S001"
    ) == []


BASE_URL = (
    "/api/v1/forecasts/comparison?"
    "sku_id=P001&store_id=S001"
)


def test_comparison_api(client, comparison_data):
    persist(comparison_data)

    response = client.get(BASE_URL)

    assert response.status_code == 200

    data = response.get_json()

    assert data["evaluation_available"] is True
    assert len(data["historical"]) == 1
    assert len(data["future"]) == 1
    assert data["summary"]["wape"] == 5
    assert data["summary"]["total_forecast_units"] == 110


def test_missing_evaluation(client, comparison_data):
    response = client.get(BASE_URL)

    assert response.status_code == 200

    data = response.get_json()

    assert data["evaluation_available"] is False
    assert data["historical"] == []
    assert data["summary"]["wape"] is None
    assert len(data["future"]) == 1


def test_unknown_run(client, comparison_data):
    response = client.get(
        BASE_URL + "&run_id=unknown"
    )

    assert response.status_code == 404


def test_missing_parameters(client):
    response = client.get(
        "/api/v1/forecasts/comparison"
    )

    assert response.status_code == 400