
from datetime import datetime
from uuid import uuid4

from app import create_app
from app.extensions import db
from app.models import SKU, Store, ReplenishmentRec, Approval

# T-08: Reject without reason
def test_reject_without_reason_returns_400():
    app = create_app()

    with app.test_client() as client:
        response = client.post(
            "/api/v1/recommendations/INVALID_ID/decision",
            json={"decision": "reject"}
        )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Reason is required"


# T-09: Prevent duplicate decisions
def test_decision_on_decided_recommendation_returns_409():
    app = create_app()

    with app.app_context():
        sku = db.session.get(SKU, "SKU001")
        store = db.session.get(Store, "STORE001")

        assert sku is not None
        assert store is not None

        rec_id = str(uuid4())

        recommendation = ReplenishmentRec(
            rec_id=rec_id,
            sku_id=sku.sku_id,
            store_id=store.store_id,
            created_at=datetime.utcnow(),
            reorder_point=10,
            safety_stock=5,
            order_qty=12,
            order_value=120,
            status="pending",
            drivers={}
        )

        db.session.add(recommendation)
        db.session.commit()

        try:
            with app.test_client() as client:
                # First decision should succeed
                first_response = client.post(
                    f"/api/v1/recommendations/{rec_id}/decision",
                    json={"decision": "approve"}
                )

                assert first_response.status_code == 200

                # Second decision should be rejected
                second_response = client.post(
                    f"/api/v1/recommendations/{rec_id}/decision",
                    json={"decision": "approve"}
                )

                assert second_response.status_code == 409

        finally:
            db.session.query(Approval).filter_by(
                rec_id=rec_id
            ).delete(synchronize_session=False)

            db.session.query(ReplenishmentRec).filter_by(
                rec_id=rec_id
            ).delete(synchronize_session=False)

            db.session.commit()
