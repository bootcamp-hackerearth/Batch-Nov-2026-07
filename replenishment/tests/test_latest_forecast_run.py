from datetime import date, datetime, timedelta

import pytest

from app.extensions import db

from app.db_models import (
    SKU,
    Store,
    Forecast,
    ForecastRun
)


def create_run(created_at, units, status="completed"):
    run = ForecastRun(
        horizon_weeks=8,
        status="queued",
        active_slot=1,
        created_at=created_at
    )

    db.session.add(run)
    db.session.flush()

    if status in ("completed", "failed"):
        run.status = status
        run.active_slot = None

    else:
        run.status = status

    if units is not None:
        for week in range(8):
            forecast = Forecast(
                run_id=run.run_id,
                sku_id="P001",
                store_id="S001",
                week_start=(
                    date(2026, 12, 28)
                    + timedelta(weeks=week)
                ),
                model="baseline",
                units=units,
                provisional=False
            )

            db.session.add(forecast)

    db.session.commit()

    return run.run_id


@pytest.fixture
def master_data(app):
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

    db.session.add_all([sku, store])
    db.session.commit()


@pytest.fixture
def historical_runs(master_data):
    old_run = create_run(
        datetime(2026, 12, 27, 10),
        100
    )

    latest_run = create_run(
        datetime(2026, 12, 28, 10),
        200
    )

    return old_run, latest_run


BASE_URL = (
    "/api/v1/forecasts?"
    "sku_id=P001&store_id=S001"
)


def test_latest_run_default(client, historical_runs):
    response = client.get(BASE_URL)

    assert response.status_code == 200

    rows = response.get_json()

    assert len(rows) == 8

    assert all(
        row["units"] == 200
        for row in rows
    )


def test_historical_run_access(
    client, historical_runs
):
    old_run, _ = historical_runs

    response = client.get(
        f"{BASE_URL}&run_id={old_run}"
    )

    assert response.status_code == 200

    rows = response.get_json()

    assert len(rows) == 8

    assert all(
        row["units"] == 100
        for row in rows
    )


def test_queued_run_does_not_replace_completed(
    client, historical_runs
):
    create_run(
        datetime(2026, 12, 29, 10),
        None,
        status="queued"
    )

    response = client.get(BASE_URL)

    assert response.status_code == 200

    rows = response.get_json()

    assert len(rows) == 8
    assert rows[0]["units"] == 200


def test_failed_run_does_not_replace_completed(
    client, historical_runs
):
    create_run(
        datetime(2026, 12, 29, 10),
        None,
        status="failed"
    )

    response = client.get(BASE_URL)

    assert response.status_code == 200
    assert response.get_json()[0]["units"] == 200


def test_no_completed_run(client, master_data):
    create_run(
        datetime(2026, 12, 29, 10),
        None,
        status="queued"
    )

    response = client.get(BASE_URL)

    assert response.status_code == 200
    assert response.get_json() == []


def test_unknown_run(client, historical_runs):
    response = client.get(
        f"{BASE_URL}&run_id=unknown"
    )

    assert response.status_code == 200
    assert response.get_json() == []


def test_historical_records_preserved(
    client, historical_runs
):
    response = client.get(BASE_URL)

    assert len(response.get_json()) == 8

    assert Forecast.query.count() == 16


def test_latest_run_with_explanations(
    client, historical_runs
):
    response = client.get(
        f"{BASE_URL}&include_explanations=true"
    )

    assert response.status_code == 200

    rows = response.get_json()

    assert len(rows) == 8

    assert all(
        "explanation" in row
        for row in rows
    )