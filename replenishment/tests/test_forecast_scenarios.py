
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from app import create_app
from app.extensions import db
from app.models import SKU, Store, Forecast
import app.routes as routes


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def forecast_data(app):
    suffix = uuid4().hex[:8]
    sku_id = f"TEST_SKU_{suffix}"
    store_id = f"TEST_STORE_{suffix}"
    run_id = str(uuid4())

    with app.app_context():
        sku = SKU(
            sku_id=sku_id,
            category=f"TEST_CATEGORY_{suffix}",
            case_pack=1,
            moq=0,
            lead_time_days=5,
            unit_cost=Decimal("10.00")
        )

        store = Store(
            store_id=store_id,
            format="test",
            region="test"
        )

        db.session.add_all([sku, store])
        db.session.flush()

        forecast = Forecast(
            run_id=run_id,
            sku_id=sku_id,
            store_id=store_id,
            week_start=date.today() + timedelta(days=7),
            model="category_average",
            units=Decimal("25.00"),
            provisional=False
        )

        db.session.add(forecast)
        db.session.commit()

        yield {
            "sku_id": sku_id,
            "store_id": store_id,
            "run_id": run_id
        }

        Forecast.query.filter_by(
            run_id=run_id
        ).delete(synchronize_session=False)

        SKU.query.filter_by(
            sku_id=sku_id
        ).delete(synchronize_session=False)

        Store.query.filter_by(
            store_id=store_id
        ).delete(synchronize_session=False)

        db.session.commit()


def test_F01_default_horizon_is_8(client, monkeypatch):
    called = {}

    def fake_generate(horizon_weeks):
        called["horizon"] = horizon_weeks
        return str(uuid4()), 8

    monkeypatch.setattr(
        routes,
        "generate_forecasts",
        fake_generate
    )

    response = client.post(
        "/api/v1/forecasts/runs",
        json={}
    )

    assert response.status_code == 200
    assert called["horizon"] == 8
    assert response.json["status"] == "completed"


def test_F02_custom_horizon_4(client, monkeypatch):
    called = {}

    def fake_generate(horizon_weeks):
        called["horizon"] = horizon_weeks
        return str(uuid4()), 4

    monkeypatch.setattr(
        routes,
        "generate_forecasts",
        fake_generate
    )

    response = client.post(
        "/api/v1/forecasts/runs",
        json={"horizon_weeks": 4}
    )

    assert response.status_code == 200
    assert called["horizon"] == 4


def test_F03_missing_request_body(client):
    response = client.post(
        "/api/v1/forecasts/runs"
    )

    assert response.status_code == 400


def test_F04_zero_horizon(client):
    response = client.post(
        "/api/v1/forecasts/runs",
        json={"horizon_weeks": 0}
    )

    assert response.status_code == 400


def test_F05_negative_horizon(client):
    response = client.post(
        "/api/v1/forecasts/runs",
        json={"horizon_weeks": -2}
    )

    assert response.status_code == 400


def test_F06_decimal_horizon(client):
    response = client.post(
        "/api/v1/forecasts/runs",
        json={"horizon_weeks": 4.5}
    )

    assert response.status_code == 400


def test_F07_string_horizon(client):
    response = client.post(
        "/api/v1/forecasts/runs",
        json={"horizon_weeks": "8"}
    )

    assert response.status_code == 400


def test_F08_boolean_horizon(client):
    response = client.post(
        "/api/v1/forecasts/runs",
        json={"horizon_weeks": True}
    )

    assert response.status_code == 400


def test_F10_filter_by_sku_and_store(client, forecast_data):
    response = client.get(
        "/api/v1/forecasts",
        query_string={
            "sku_id": forecast_data["sku_id"],
            "store_id": forecast_data["store_id"]
        }
    )

    assert response.status_code == 200
    assert len(response.json["forecasts"]) == 1
    assert response.json["forecasts"][0]["sku_id"] == forecast_data["sku_id"]
    assert response.json["forecasts"][0]["store_id"] == forecast_data["store_id"]


def test_F11_missing_sku_filter(client, forecast_data):
    response = client.get(
        "/api/v1/forecasts",
        query_string={
            "store_id": forecast_data["store_id"]
        }
    )

    assert response.status_code == 200
    assert all(
        item["store_id"] == forecast_data["store_id"]
        for item in response.json["forecasts"]
    )


def test_F12_missing_store_filter(client, forecast_data):
    response = client.get(
        "/api/v1/forecasts",
        query_string={
            "sku_id": forecast_data["sku_id"]
        }
    )

    assert response.status_code == 200
    assert all(
        item["sku_id"] == forecast_data["sku_id"]
        for item in response.json["forecasts"]
    )


def test_F13_unknown_sku(client):
    response = client.get(
        "/api/v1/forecasts",
        query_string={"sku_id": "UNKNOWN_SKU"}
    )

    assert response.status_code == 404


def test_F14_unknown_store(client):
    response = client.get(
        "/api/v1/forecasts",
        query_string={"store_id": "UNKNOWN_STORE"}
    )

    assert response.status_code == 404


def test_F15_empty_sku_filter(client):
    response = client.get(
        "/api/v1/forecasts?sku_id="
    )

    assert response.status_code == 400


def test_F16_empty_store_filter(client):
    response = client.get(
        "/api/v1/forecasts?store_id="
    )

    assert response.status_code == 400
