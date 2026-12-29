from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import date, timedelta

from app import create_app
from app.extensions import db

from app.db_models import (
    SKU,
    Store,
    Inventory,
    ForecastRun,
    Forecast,
    ReplenishmentRec,
    PurchaseOrder
)

from app.replenish.generator import (
    generate_recommendations
)

from app.forecasting.engine import (
    process_queued_run
)


TEST_DATABASE = "replenishment_sprint3_concurrency"


def verify_database():
    if db.engine.dialect.name != "mysql":
        raise RuntimeError(
            "MySQL database is required"
        )

    if db.engine.url.database != TEST_DATABASE:
        raise RuntimeError(
            "Unsafe database. Testing stopped."
        )


def prepare_database():
    verify_database()

    # Reset only the dedicated testing database.
    db.drop_all()
    db.create_all()

    sku = SKU(
        sku_id="P001",
        product_name="Concurrency Test Rice",
        category="Grocery",
        case_pack=12,
        moq=24,
        lead_time_days=7,
        unit_cost=20
    )

    store = Store(
        store_id="S001",
        format="standard",
        region="Chennai"
    )

    db.session.add_all([sku, store])
    db.session.flush()

    inventory = Inventory(
        sku_id="P001",
        store_id="S001",
        on_hand=100,
        on_order=50
    )

    db.session.add(inventory)

    db.session.commit()


def concurrent_post(app, url, payload=None):

    barrier = Barrier(2)

    def worker():
        with app.test_client() as client:

            barrier.wait(timeout=15)

            response = client.post(
                url,
                json=payload
            )

            return (
                response.status_code,
                response.get_json()
            )

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        futures = [
            executor.submit(worker)
            for _ in range(2)
        ]

        return [
            future.result(timeout=120)
            for future in futures
        ]


def verify_forecast_requests(app):

    results = concurrent_post(
        app,
        "/api/v1/forecasts/runs",
        {"horizon_weeks": 8}
    )

    statuses = sorted(
        status for status, _ in results
    )

    assert statuses == [202, 409], results

    with app.app_context():

        assert ForecastRun.query.filter_by(
            active_slot=1
        ).count() == 1

        run = ForecastRun.query.filter_by(
            active_slot=1
        ).first()

        run_id = run.run_id

    print(
        "[PASS] Concurrent forecast requests:",
        statuses
    )

    return run_id


def verify_forecast_workers(app, run_id):

    barrier = Barrier(2)

    def worker():
        with app.app_context():

            barrier.wait(timeout=15)

            try:
                return process_queued_run()

            except Exception as exc:
                return exc

    # No sales history is seeded for this test.
    # One worker should fail the empty-history run;
    # the other should find no queued run.

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        futures = [
            executor.submit(worker)
            for _ in range(2)
        ]

        results = [
            future.result(timeout=120)
            for future in futures
        ]

    errors = [
        result for result in results
        if isinstance(result, Exception)
    ]

    assert len(errors) == 1, results
    assert isinstance(errors[0], ValueError), results
    assert results.count(None) == 1, results

    with app.app_context():

        run = db.session.get(
            ForecastRun,
            run_id
        )

        assert run.status == "failed"
        assert run.active_slot is None

        assert Forecast.query.filter_by(
            run_id=run_id
        ).count() == 0

    print(
        "[PASS] Concurrent worker failure recovery"
    )


def seed_forecast():

    run = ForecastRun(
        horizon_weeks=8,
        status="queued",
        active_slot=1
    )

    db.session.add(run)
    db.session.flush()

    run.status = "completed"
    run.active_slot = None

    start = date(2026, 12, 28)

    for week in range(8):

        forecast = Forecast(
            run_id=run.run_id,
            sku_id="P001",
            store_id="S001",
            week_start=(
                start + timedelta(weeks=week)
            ),
            units=270,
            model="baseline",
            provisional=False
        )

        db.session.add(forecast)

    db.session.commit()


def verify_initial_recommendation():

    result = generate_recommendations()

    assert result["created"] == 1, result

    recommendation = (
        ReplenishmentRec.query.one()
    )

    assert recommendation.order_qty == 2016

    assert recommendation.status == (
        "auto_approved"
    )

    rec_id = recommendation.rec_id

    repeated = generate_recommendations()

    assert repeated["created"] == 0
    assert ReplenishmentRec.query.count() == 1

    print(
        "[PASS] Duplicate recommendation prevention"
    )

    return rec_id


def verify_order_placement(app, rec_id):

    results = concurrent_post(
        app,
        "/api/v1/orders",
        {"rec_id": rec_id}
    )

    statuses = sorted(
        status for status, _ in results
    )

    assert statuses == [201, 409], results

    with app.app_context():

        assert PurchaseOrder.query.count() == 1

        order = PurchaseOrder.query.one()

        inventory = db.session.get(
            Inventory,
            ("P001", "S001")
        )

        assert inventory.on_hand == 100
        assert inventory.on_order == 2066
        assert inventory.inventory_position == 2166

        order_id = order.order_id

    print(
        "[PASS] Concurrent order placement:",
        statuses
    )

    return order_id


def verify_order_receipt(app, order_id):

    results = concurrent_post(
        app,
        f"/api/v1/orders/{order_id}/receive"
    )

    statuses = sorted(
        status for status, _ in results
    )

    assert statuses == [200, 409], results

    with app.app_context():

        order = db.session.get(
            PurchaseOrder,
            order_id
        )

        inventory = db.session.get(
            Inventory,
            ("P001", "S001")
        )

        assert order.status == "received"

        assert inventory.on_hand == 2116
        assert inventory.on_order == 50
        assert inventory.inventory_position == 2166

    print(
        "[PASS] Concurrent order receipt:",
        statuses
    )


def verify_regeneration(stage):

    result = generate_recommendations()

    assert result["created"] == 0, result
    assert result["not_required"] == 1, result

    print(
        f"[PASS] Replenishment after {stage}"
    )


def verify_new_demand():

    inventory = db.session.get(
        Inventory,
        ("P001", "S001")
    )

    # Simulate consumption of 2016 available units.
    inventory.on_hand -= 2016

    db.session.commit()

    result = generate_recommendations()

    assert result["created"] == 1, result

    assert ReplenishmentRec.query.count() == 2

    print(
        "[PASS] New recommendation after consumption"
    )


def main():

    app = create_app()

    with app.app_context():

        verify_database()

        print("=" * 60)
        print("MYSQL CONCURRENCY VERIFICATION")
        print("=" * 60)

        print(
            "Database:",
            db.engine.url.database
        )

        prepare_database()

    run_id = verify_forecast_requests(app)

    verify_forecast_workers(app, run_id)

    with app.app_context():

        seed_forecast()

        rec_id = verify_initial_recommendation()

    order_id = verify_order_placement(
        app,
        rec_id
    )

    with app.app_context():

        verify_regeneration("order placement")

    verify_order_receipt(app, order_id)

    with app.app_context():

        verify_regeneration("stock receipt")

        verify_new_demand()

    print("=" * 60)
    print("ALL CONCURRENCY CHECKS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()