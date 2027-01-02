from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import uuid
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app import create_app
from app.extensions import db

from app.models import (
    SKU,
    Store,
    Forecast,
    ForecastRun,
    SalesDaily,
    ReplenishmentRec,
    Approval,
    InventoryStock
)

@pytest.fixture
def replenishment_app():
    app = create_app()

    with app.app_context():

        assert db.engine.url.database == "replenishment_schema_test"

        app.config["APPROVAL_THRESHOLD_INR"] = 50000
        app.config["SERVICE_LEVEL_Z"] = 1.65
        app.config["FORECAST_HORIZON_WEEKS"] = 8

        suffix = uuid.uuid4().hex[:8]

        sku_id = f"TEST-REC-SKU-{suffix}"
        store_id = f"TEST-REC-STORE-{suffix}"
        run_id = str(uuid.uuid4())

        forecast_start = date(2027, 1, 4)

        try:
            sku = SKU(
                sku_id=sku_id,
                product_name="Test Replenishment Product",
                category="ReplenishmentTest",
                case_pack=6,
                moq=0,
                lead_time_days=5,
                unit_cost=Decimal("100.00"),
                is_discontinued=False
            )

            store = Store(
                store_id=store_id,
                store_name="Test Replenishment Store",
                format="standard",
                region="South"
            )

            run = ForecastRun(
                run_id=run_id,
                status="completed",
                horizon_weeks=8
            )

            db.session.add_all([sku, store, run])
            db.session.flush()

            # Create eight weekly forecasts
            for offset in range(8):
                db.session.add(
                    Forecast(
                        run_id=run_id,
                        sku_id=sku_id,
                        store_id=store_id,
                        week_start=forecast_start + timedelta(
                            weeks=offset
                        ),
                        model="baseline",
                        units=Decimal("70.00"),
                        provisional=False
                    )
                )

            # Create 56 days of daily sales
            start_date = forecast_start - timedelta(days=56)

            for offset in range(56):
                units = 8 if offset % 2 == 0 else 12

                db.session.add(
                    SalesDaily(
                        sku_id=sku_id,
                        store_id=store_id,
                        sale_date=start_date + timedelta(
                            days=offset
                        ),
                        units=units,
                        net_sales=Decimal(units) * sku.unit_cost
                    )
                )

            db.session.commit()

            yield app, sku_id, store_id, run_id

        finally:
            db.session.rollback()
            InventoryStock.query.filter_by(
                sku_id=sku_id,
                store_id=store_id
            ).delete()
            recommendations = ReplenishmentRec.query.filter_by(
                sku_id=sku_id,
                store_id=store_id
            ).all()

            for recommendation in recommendations:
                Approval.query.filter_by(
                    rec_id=recommendation.rec_id
                ).delete()

                db.session.delete(recommendation)

            db.session.flush()

            Forecast.query.filter_by(
                run_id=run_id
            ).delete()

            SalesDaily.query.filter_by(
                sku_id=sku_id,
                store_id=store_id
            ).delete()

            db.session.flush()

            ForecastRun.query.filter_by(
                run_id=run_id
            ).delete()

            SKU.query.filter_by(
                sku_id=sku_id
            ).delete()

            Store.query.filter_by(
                store_id=store_id
            ).delete()

            db.session.commit()


def generate_recommendation(
    app,
    sku_id,
    store_id,
    on_hand=0,
    on_order=0
):
    return app.test_client().post(
        "/api/v1/recommendations/generate",
        json={
            "sku_id": sku_id,
            "store_id": store_id,
            "on_hand": on_hand,
            "on_order": on_order
        }
    )


def test_generate_pending_recommendation(replenishment_app):
    app, sku_id, store_id, run_id = replenishment_app

    response = generate_recommendation(
        app, sku_id, store_id
    )

    assert response.status_code == 201

    result = response.get_json()

    assert result["forecast_run_id"] == run_id
    assert result["forecast_units_next_8w"] == 560
    assert result["daily_demand"] == 10
    assert result["sigma_daily"] == 2
    assert result["safety_stock"] == 7.38
    assert result["reorder_point"] == 57.38
    assert result["order_qty"] == 570
    assert result["order_value"] == 57000
    assert result["status"] == "pending"
    assert len(result["drivers"]) == 3

    record = db.session.get(
        ReplenishmentRec,
        result["rec_id"]
    )

    assert record is not None
    assert record.status == "pending"


def test_auto_approved_recommendation(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app

    app.config["APPROVAL_THRESHOLD_INR"] = 60000

    response = generate_recommendation(
        app, sku_id, store_id
    )

    assert response.status_code == 201
    assert response.get_json()["status"] == "auto_approved"


def test_sufficient_stock(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app

    response = generate_recommendation(
        app, sku_id, store_id, on_hand=1000
    )

    assert response.status_code == 200

    assert response.get_json()["message"] == (
        "Replenishment is not required"
    )

    assert ReplenishmentRec.query.filter_by(
        sku_id=sku_id,
        store_id=store_id
    ).count() == 0


def test_discontinued_sku(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app

    sku = db.session.get(SKU, sku_id)
    sku.is_discontinued = True
    db.session.commit()

    response = generate_recommendation(
        app, sku_id, store_id
    )

    assert response.status_code == 400
    assert "discontinued" in response.get_json()["error"].lower()

    assert ReplenishmentRec.query.filter_by(
        sku_id=sku_id,
        store_id=store_id
    ).count() == 0


def test_incomplete_daily_history(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app

    record = SalesDaily.query.filter_by(
        sku_id=sku_id,
        store_id=store_id
    ).first()

    db.session.delete(record)
    db.session.commit()

    response = generate_recommendation(
        app, sku_id, store_id
    )

    assert response.status_code == 400
    assert "56-day" in response.get_json()["error"]


def test_invalid_stock_quantity(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app

    response = generate_recommendation(
        app, sku_id, store_id, on_hand=-10
    )

    assert response.status_code == 400


def test_recommendation_approval(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app

    response = generate_recommendation(
        app, sku_id, store_id
    )

    assert response.status_code == 201

    rec_id = response.get_json()["rec_id"]

    client = app.test_client()

    response = client.get(
        "/api/v1/recommendations?status=pending"
    )

    assert response.status_code == 200

    assert any(
        record["rec_id"] == rec_id
        for record in response.get_json()
    )

    response = client.post(
        f"/api/v1/recommendations/{rec_id}/decision",
        json={"decision": "approve"}
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == "approved"

    approval = Approval.query.filter_by(
        rec_id=rec_id
    ).first()

    assert approval is not None
    assert approval.decision == "approve"
def save_test_inventory(sku_id, store_id, on_hand=10, on_order=0):
    stock = InventoryStock(
        sku_id=sku_id,
        store_id=store_id,
        on_hand=on_hand,
        on_order=on_order
    )
    db.session.add(stock)
    db.session.commit()


def generate_from_inventory(app, sku_id, store_id):
    return app.test_client().post(
        "/api/v1/recommendations/generate",
        json={
            "sku_id": sku_id,
            "store_id": store_id
        }
    )


def test_generate_from_saved_inventory(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app
    save_test_inventory(sku_id, store_id, 10, 5)

    response = generate_from_inventory(app, sku_id, store_id)

    assert response.status_code == 201
    result = response.get_json()

    assert result["inventory_source"] == "saved"
    assert result["on_hand"] == 10
    assert result["on_order"] == 5
    assert result["stock_position"] == 15
    assert result["order_qty"] == 558
    assert result["order_value"] == 55800
    assert len(result["drivers"]) == 3


def test_missing_saved_inventory(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app

    response = generate_from_inventory(app, sku_id, store_id)

    assert response.status_code == 404
    assert "inventory" in response.get_json()["error"].lower()


def test_sufficient_saved_inventory(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app
    save_test_inventory(sku_id, store_id, 1000, 0)

    response = generate_from_inventory(app, sku_id, store_id)

    assert response.status_code == 200
    assert response.get_json()["message"] == (
        "Replenishment is not required"
    )

    assert ReplenishmentRec.query.filter_by(
        sku_id=sku_id,
        store_id=store_id
    ).count() == 0


@pytest.mark.parametrize("status", [
    "pending", "approved", "auto_approved"
])
def test_duplicate_active_recommendation(
    replenishment_app, status
):
    app, sku_id, store_id, _ = replenishment_app
    save_test_inventory(sku_id, store_id, 0, 0)

    first = generate_from_inventory(app, sku_id, store_id)
    assert first.status_code == 201

    rec_id = first.get_json()["rec_id"]
    record = db.session.get(ReplenishmentRec, rec_id)
    record.status = status
    db.session.commit()

    second = generate_from_inventory(app, sku_id, store_id)

    assert second.status_code == 409
    assert second.get_json()["rec_id"] == rec_id
    assert second.get_json()["status"] == status

    assert ReplenishmentRec.query.filter_by(
        sku_id=sku_id,
        store_id=store_id
    ).count() == 1


def test_generate_after_rejection(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app
    save_test_inventory(sku_id, store_id, 0, 0)

    first = generate_from_inventory(app, sku_id, store_id)
    assert first.status_code == 201

    rec_id = first.get_json()["rec_id"]

    response = app.test_client().post(
        f"/api/v1/recommendations/{rec_id}/decision",
        json={
            "decision": "reject",
            "reason": "Test rejection"
        }
    )

    assert response.status_code == 200

    second = generate_from_inventory(app, sku_id, store_id)

    assert second.status_code == 201
    assert second.get_json()["rec_id"] != rec_id


def test_partial_stock_payload(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app

    response = app.test_client().post(
        "/api/v1/recommendations/generate",
        json={
            "sku_id": sku_id,
            "store_id": store_id,
            "on_hand": 10
        }
    )

    assert response.status_code == 400


def test_duplicate_across_generation_methods(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app
    save_test_inventory(sku_id, store_id, 0, 0)

    first = generate_recommendation(app, sku_id, store_id)
    assert first.status_code == 201
    assert first.get_json()["inventory_source"] == "manual"

    second = generate_from_inventory(app, sku_id, store_id)

    assert second.status_code == 409
    assert second.get_json()["rec_id"] == first.get_json()["rec_id"]


def test_concurrent_recommendation_generation(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app
    save_test_inventory(sku_id, store_id, 0, 0)

    barrier = Barrier(2)

    def send_request():
        with app.test_client() as client:
            barrier.wait(timeout=10)

            response = client.post(
                "/api/v1/recommendations/generate",
                json={
                    "sku_id": sku_id,
                    "store_id": store_id
                }
            )

            return response.status_code, response.get_json()

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(send_request)
        second = executor.submit(send_request)
        results = [
            first.result(timeout=60),
            second.result(timeout=60)
        ]

    assert sorted(result[0] for result in results) == [201, 409]

    created = next(data for status, data in results if status == 201)
    conflict = next(data for status, data in results if status == 409)

    assert created["rec_id"] == conflict["rec_id"]

    db.session.rollback()

    assert ReplenishmentRec.query.filter_by(
        sku_id=sku_id,
        store_id=store_id
    ).count() == 1