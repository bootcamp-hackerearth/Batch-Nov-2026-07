
import uuid

import pytest

from app import create_app
from app.extensions import db
from app.models import (
    SKU,
    Store,
    ReplenishmentRec,
    Approval
)


@pytest.fixture
def decision_app():
    app = create_app()

    suffix = uuid.uuid4().hex[:8]

    sku_id = f"TEST-DEC-SKU-{suffix}"
    store_id = f"TEST-DEC-STORE-{suffix}"

    with app.app_context():

        try:
            sku = SKU(
                sku_id=sku_id,
                product_name="Decision Test Product",
                category="DecisionTest",
                case_pack=6,
                moq=0,
                lead_time_days=5,
                unit_cost=50
            )

            store = Store(
                store_id=store_id,
                store_name="Decision Test Store",
                format="standard",
                region="South"
            )

            db.session.add_all([sku, store])
            db.session.commit()

            yield app, sku_id, store_id

        finally:
            db.session.rollback()

            recommendations = (
                ReplenishmentRec.query.filter_by(
                    sku_id=sku_id,
                    store_id=store_id
                ).all()
            )

            for recommendation in recommendations:
                Approval.query.filter_by(
                    rec_id=recommendation.rec_id
                ).delete()

                db.session.delete(recommendation)

            db.session.flush()

            SKU.query.filter_by(
                sku_id=sku_id
            ).delete()

            Store.query.filter_by(
                store_id=store_id
            ).delete()

            db.session.commit()


def create_recommendation(sku_id, store_id, status):
    recommendation = ReplenishmentRec(
        rec_id=str(uuid.uuid4()),
        sku_id=sku_id,
        store_id=store_id,
        reorder_point=100,
        safety_stock=20,
        order_qty=60,
        order_value=3000,
        status=status,
        drivers=[]
    )

    db.session.add(recommendation)
    db.session.commit()

    return recommendation


def test_reject_recommendation_without_reason(decision_app):
    app, sku_id, store_id = decision_app

    recommendation = create_recommendation(
        sku_id, store_id, "pending"
    )

    rec_id = recommendation.rec_id

    response = app.test_client().post(
        f"/api/v1/recommendations/{rec_id}/decision",
        json={"decision": "reject"}
    )

    assert response.status_code == 400

    assert response.get_json()["error"] == (
        "Reason is required for rejection"
    )

    db.session.rollback()

    record = db.session.get(ReplenishmentRec, rec_id)

    assert record.status == "pending"


def test_decide_already_approved_recommendation(decision_app):
    app, sku_id, store_id = decision_app

    recommendation = create_recommendation(
        sku_id, store_id, "approved"
    )

    rec_id = recommendation.rec_id

    response = app.test_client().post(
        f"/api/v1/recommendations/{rec_id}/decision",
        json={"decision": "approve"}
    )

    assert response.status_code == 409

    assert response.get_json()["error"] == (
        "Recommendation already decided"
    )

    db.session.rollback()

    record = db.session.get(ReplenishmentRec, rec_id)

    assert record.status == "approved"
