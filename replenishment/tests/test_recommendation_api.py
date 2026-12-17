from decimal import Decimal

import pytest

from app import create_app
from app.db.models import Sku, Store, ReplenishmentRec
from app.extensions import database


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

def test_reject_without_reason_returns_400_and_preserves_status(client):
    """Rejecting a recommendation without a reason should return 400."""

    sku = Sku(
        sku_id="SKU001",
        category="Food",
        case_pack=10,
        moq=0,
        lead_time_days=7,
        unit_cost=Decimal("5.00"),
    )

    store = Store(
        store_id="STORE001",
        format="Supermarket",
        region="South",
    )

    database.session.add_all([sku, store])
    database.session.commit()

    recommendation = ReplenishmentRec(
        sku_id="SKU001",
        store_id="STORE001",
        reorder_point=Decimal("20.00"),
        safety_stock=Decimal("10.00"),
        order_qty=10,
        order_value=Decimal("50.00"),
        status="pending",
        drivers=[],
    )

    database.session.add(recommendation)
    database.session.commit()

    response = client.post(
        f"/api/v1/recommendations/{recommendation.rec_id}/decision",
        json={
            "approver": "test_user",
            "decision": "reject",
            "reason": "",
        },
    )

    assert response.status_code == 400

    database.session.refresh(recommendation)

    assert recommendation.status == "pending"

def test_decision_on_approved_recommendation_returns_409(client):
    """An already approved recommendation cannot be approved again."""

    sku = Sku(
        sku_id="SKU002",
        category="Food",
        case_pack=10,
        moq=0,
        lead_time_days=7,
        unit_cost=Decimal("5.00"),
    )

    store = Store(
        store_id="STORE002",
        format="Supermarket",
        region="South",
    )

    database.session.add_all([sku, store])
    database.session.commit()

    recommendation = ReplenishmentRec(
        sku_id="SKU002",
        store_id="STORE002",
        reorder_point=Decimal("20.00"),
        safety_stock=Decimal("10.00"),
        order_qty=10,
        order_value=Decimal("50.00"),
        status="approved",
        drivers=[],
    )

    database.session.add(recommendation)
    database.session.commit()

    response = client.post(
        f"/api/v1/recommendations/{recommendation.rec_id}/decision",
        json={
            "approver": "test_user",
            "decision": "approve",
        },
    )

    assert response.status_code == 409

    database.session.refresh(recommendation)

    assert recommendation.status == "approved"