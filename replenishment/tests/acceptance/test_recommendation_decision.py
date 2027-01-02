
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
def test_approval_history(decision_app):
    app, sku_id, store_id = decision_app
    client = app.test_client()

    approved = create_recommendation(sku_id, store_id, "pending")
    approved_id = approved.rec_id

    rejected = create_recommendation(sku_id, store_id, "pending")
    rejected_id = rejected.rec_id

    response = client.post(
        f"/api/v1/recommendations/{approved_id}/decision",
        json={"decision": "approve"}
    )
    assert response.status_code == 200

    response = client.post(
        f"/api/v1/recommendations/{rejected_id}/decision",
        json={"decision": "reject", "reason": "Test rejection"}
    )
    assert response.status_code == 200

    response = client.get(
        f"/api/v1/approvals?store_id={store_id}"
    )
    assert response.status_code == 200

    records = response.get_json()
    assert len(records) == 2

    by_id = {record["rec_id"]: record for record in records}

    assert by_id[approved_id]["decision"] == "approve"
    assert by_id[approved_id]["reason"] is None
    assert by_id[rejected_id]["decision"] == "reject"
    assert by_id[rejected_id]["reason"] == "Test rejection"

    for record in records:
        assert record["sku_id"] == sku_id
        assert record["store_id"] == store_id
        assert record["product_name"] == "Decision Test Product"
        assert record["store_name"] == "Decision Test Store"
        assert record["approver"] == "manager"
        assert record["order_qty"] == 60
        assert record["order_value"] == 3000
        assert record["decided_at"]

    response = client.get(
        f"/api/v1/approvals?store_id={store_id}&decision=reject"
    )
    assert response.status_code == 200
    assert len(response.get_json()) == 1
    assert response.get_json()[0]["rec_id"] == rejected_id

    response = client.get(
        f"/api/v1/approvals?store_id={store_id}&decision=approve"
    )
    assert response.status_code == 200
    assert len(response.get_json()) == 1
    assert response.get_json()[0]["rec_id"] == approved_id


def test_invalid_approval_filters(decision_app):
    app, _, _ = decision_app
    client = app.test_client()

    assert client.get(
        "/api/v1/approvals?decision=invalid"
    ).status_code == 400

    assert client.get(
        "/api/v1/approvals?store_id=UNKNOWN-STORE"
    ).status_code == 404


def test_invalid_decision_payload(decision_app):
    app, sku_id, store_id = decision_app
    recommendation = create_recommendation(
        sku_id, store_id, "pending"
    )
    rec_id = recommendation.rec_id
    client = app.test_client()

    endpoint = f"/api/v1/recommendations/{rec_id}/decision"

    assert client.post(
        endpoint, json=["approve"]
    ).status_code == 400

    assert client.post(
        endpoint,
        json={"decision": "reject", "reason": "x" * 256}
    ).status_code == 400

    db.session.rollback()

    assert db.session.get(
        ReplenishmentRec, rec_id
    ).status == "pending"

    assert Approval.query.filter_by(rec_id=rec_id).count() == 0


def test_concurrent_decisions(decision_app):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    app, sku_id, store_id = decision_app
    recommendation = create_recommendation(
        sku_id, store_id, "pending"
    )
    rec_id = recommendation.rec_id
    barrier = Barrier(2)

    def submit_decision(decision):
        with app.test_client() as client:
            barrier.wait(timeout=10)

            response = client.post(
                f"/api/v1/recommendations/{rec_id}/decision",
                json={
                    "decision": decision,
                    "reason": "Concurrent rejection test"
                }
            )
            return response.status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(
            submit_decision, ["approve", "reject"]
        ))

    assert sorted(results) == [200, 409]

    db.session.rollback()

    approvals = Approval.query.filter_by(rec_id=rec_id).all()
    assert len(approvals) == 1

    record = db.session.get(ReplenishmentRec, rec_id)
    expected_status = (
        "approved" if approvals[0].decision == "approve"
        else "rejected"
    )
    assert record.status == expected_status