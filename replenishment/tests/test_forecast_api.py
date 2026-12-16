"""Tests for the forecast API."""

from app import create_app
from app.db.models import ForecastRun
from app.extensions import database

from datetime import date
from decimal import Decimal

from app.db.models import Sku, Store, Forecast

import pytest


@pytest.fixture
def client(monkeypatch):
    """Create a Flask test client with a temporary SQLite database."""

    monkeypatch.setenv("DATABASE_URL", "sqlite://")

    app = create_app()
    app.config["TESTING"] = True

    with app.app_context():
        database.create_all()

        with app.test_client() as client:
            yield client

        database.session.remove()
        database.drop_all()


def test_create_forecast_run_returns_202(client):
    """A valid request should create a queued forecast run."""

    response = client.post(
        "/api/v1/forecasts/runs",
        json={"horizon_weeks": 8},
    )

    assert response.status_code == 202

    result = response.get_json()

    assert result["run_id"] is not None
    assert result["status"] == "queued"

    run = database.session.get(ForecastRun, result["run_id"])

    assert run is not None
    assert run.horizon_weeks == 8


def test_create_forecast_run_without_horizon_returns_400(client):
    """A request without horizon_weeks should return 400."""

    response = client.post(
        "/api/v1/forecasts/runs",
        json={},
    )

    assert response.status_code == 400


def test_create_forecast_run_when_another_is_queued_returns_409(client):
    """A second forecast run should be rejected while one is queued."""

    first_response = client.post(
        "/api/v1/forecasts/runs",
        json={"horizon_weeks": 8},
    )

    assert first_response.status_code == 202

    second_response = client.post(
        "/api/v1/forecasts/runs",
        json={"horizon_weeks": 8},
    )

    assert second_response.status_code == 409

def test_get_forecasts_returns_records(client):
    """The API should return forecasts for existing SKU and store."""

    database.session.add(Sku(
        sku_id="SKU001",
        category="Food",
        case_pack=10,
        moq=10,
        lead_time_days=7,
        unit_cost=Decimal("5.00"),
    ))

    database.session.add(Store(
        store_id="STORE001",
        format="Supermarket",
        region="South",
    ))

    database.session.commit()

    forecast = Forecast(
        run_id="11111111-1111-1111-1111-111111111111",
        sku_id="SKU001",
        store_id="STORE001",
        week_start=date(2026, 12, 7),
        model="baseline",
        units=Decimal("25.50"),
        provisional=False,
    )

    database.session.add(forecast)
    database.session.commit()

    response = client.get("/api/v1/forecasts?sku_id=SKU001&store_id=STORE001")

    assert response.status_code == 200

    result = response.get_json()

    assert len(result) == 1
    assert result[0]["week_start"] == "2026-12-07"
    assert result[0]["model"] == "baseline"
    assert result[0]["units"] == 25.5
    assert result[0]["provisional"] is False


def test_get_forecasts_unknown_sku_returns_404(client):
    """An unknown SKU should return 404."""

    response = client.get("/api/v1/forecasts?sku_id=UNKNOWN")

    assert response.status_code == 404


def test_get_forecasts_unknown_store_returns_404(client):
    """An unknown store should return 404."""

    response = client.get("/api/v1/forecasts?store_id=UNKNOWN")

    assert response.status_code == 404