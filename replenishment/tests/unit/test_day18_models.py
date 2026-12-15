from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.db_models import (
    SKU,
    Store,
    Forecast,
    ReplenishmentRec
)


@pytest.fixture
def master_data(app):
    product = SKU(
        sku_id="P001",
        category="Grocery",
        case_pack=10,
        moq=20,
        lead_time_days=5,
        unit_cost=60.00
    )

    store = Store(
        store_id="S001",
        format="flagship",
        region="Coimbatore"
    )

    db.session.add_all([product, store])
    db.session.commit()


def test_create_forecast(master_data):
    forecast = Forecast(
        run_id=str(uuid4()),
        sku_id="P001",
        store_id="S001",
        week_start=date(2026, 12, 21),
        model="baseline",
        units=180.50,
        provisional=False
    )

    db.session.add(forecast)
    db.session.commit()

    assert Forecast.query.count() == 1
    assert forecast.to_dict()["units"] == 180.50
    assert forecast.sku.category == "Grocery"


def test_negative_forecast_units(master_data):
    forecast = Forecast(
        run_id=str(uuid4()),
        sku_id="P001",
        store_id="S001",
        week_start=date(2026, 12, 21),
        model="baseline",
        units=-10,
        provisional=False
    )

    db.session.add(forecast)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()


def create_sample_recommendation():
    return ReplenishmentRec(
        sku_id="P001",
        store_id="S001",
        reorder_point=120,
        safety_stock=20,
        order_qty=200,
        order_value=12000,
        status="auto_approved",
        drivers=[
            "Inventory below reorder point",
            "Expected demand",
            "Safety stock requirement"
        ]
    )


def test_create_recommendation(master_data):
    recommendation = create_sample_recommendation()

    db.session.add(recommendation)
    db.session.commit()

    assert recommendation.rec_id is not None
    assert recommendation.created_at is not None
    assert recommendation.order_qty == 200
    assert recommendation.to_dict()["order_value"] == 12000


def test_invalid_recommendation_status(master_data):
    recommendation = create_sample_recommendation()
    recommendation.status = "unknown"

    db.session.add(recommendation)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()


def test_invalid_recommendation_drivers(master_data):
    recommendation = create_sample_recommendation()

    with pytest.raises(ValueError):
        recommendation.drivers = "Invalid driver"


def test_json_error_response(client):
    response = client.get("/api/v1/unknown")

    assert response.status_code == 404
    assert response.is_json
    assert response.get_json()["status"] == 404
