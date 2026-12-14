
from app import create_app
from app.extensions import db
from app.models import SKU, Store, ReplenishmentRec


def test_reject_recommendation_without_reason():

    app = create_app()
    client = app.test_client()

    with app.app_context():

        sku = SKU.query.filter_by(sku_id="TEST001").first()
        store = Store.query.filter_by(store_id="TESTS001").first()

        assert sku is not None
        assert store is not None

        recommendation = ReplenishmentRec(
            rec_id="TEST-T08-001",
            sku_id="TEST001",
            store_id="TESTS001",
            reorder_point=100,
            safety_stock=20,
            order_qty=60,
            order_value=3000,
            status="pending",
            drivers=[]
        )

        db.session.add(recommendation)
        db.session.commit()

        response = client.post(
            "/api/v1/recommendations/TEST-T08-001/decision",
            json={"decision": "reject"}
        )

        assert response.status_code == 400
        assert response.get_json()["error"] == (
            "Reason is required for rejection"
        )

        # Verify recommendation remains pending
        db.session.refresh(recommendation)
        assert recommendation.status == "pending"

        db.session.delete(recommendation)
        db.session.commit()


def test_decide_already_approved_recommendation():

    app = create_app()
    client = app.test_client()

    with app.app_context():

        recommendation = ReplenishmentRec(
            rec_id="TEST-T09-001",
            sku_id="TEST001",
            store_id="TESTS001",
            reorder_point=100,
            safety_stock=20,
            order_qty=60,
            order_value=3000,
            status="approved",
            drivers=[]
        )

        db.session.add(recommendation)
        db.session.commit()

        response = client.post(
            "/api/v1/recommendations/TEST-T09-001/decision",
            json={"decision": "approve"}
        )

        assert response.status_code == 409
        assert response.get_json()["error"] == (
            "Recommendation already decided"
        )

        db.session.refresh(recommendation)
        assert recommendation.status == "approved"

        db.session.delete(recommendation)
        db.session.commit()
