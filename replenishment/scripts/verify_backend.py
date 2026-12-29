from time import perf_counter
from statistics import mean

from app import create_app
from app.extensions import db

from app.db_models import (
    SKU,
    Store,
    Inventory,
    Forecast,
    ForecastRun,
    ForecastEvaluation,
    ForecastComparison
)

from app.accuracy.storage import get_latest_completed_run


def verify_accuracy(run_id):

    rows = ForecastComparison.query.filter_by(
        run_id=run_id
    ).all()

    assert rows, "No historical comparisons"

    actual = sum(float(r.actual_units) for r in rows)

    baseline_error = sum(
        abs(float(r.actual_units) - float(r.baseline_units))
        for r in rows
    )

    selected_error = sum(
        abs(
            float(r.actual_units) -
            float(
                r.model_units
                if r.selected_model == "lightgbm"
                else r.baseline_units
            )
        )
        for r in rows
    )

    assert actual > 0

    baseline_wape = baseline_error / actual * 100
    selected_wape = selected_error / actual * 100

    improvement = (
        (baseline_wape - selected_wape)
        / baseline_wape * 100
        if baseline_wape else 0
    )

    print("\nACCURACY VERIFICATION")
    print(f"Baseline WAPE: {baseline_wape:.2f}%")
    print(f"Selected WAPE: {selected_wape:.2f}%")
    print(f"Error reduction: {improvement:.2f}%")

    print(
        "Below 5% target:",
        "Achieved" if selected_wape < 5
        else "Not achieved"
    )

    print("\nCATEGORY ACCURACY")

    evaluations = ForecastEvaluation.query.filter_by(
        run_id=run_id
    ).order_by(ForecastEvaluation.category).all()

    for row in evaluations:
        print(
            f"{row.category:16} "
            f"Baseline={row.baseline_wape:.2f}% "
            f"Model={row.model_wape:.2f}% "
            f"Selected={row.selected_model}"
        )


def verify_integrity(run_id):

    assert SKU.query.count() == 40
    assert Store.query.count() == 3
    assert Inventory.query.count() == 120

    assert Forecast.query.filter_by(
        run_id=run_id
    ).count() == 960

    assert ForecastEvaluation.query.filter_by(
        run_id=run_id
    ).count() == 8

    assert ForecastComparison.query.filter_by(
        run_id=run_id
    ).count() == 912

    assert ForecastRun.query.filter_by(
        active_slot=1
    ).count() == 0

    assert Inventory.query.filter(
        (Inventory.on_hand < 0) |
        (Inventory.on_order < 0)
    ).count() == 0

    assert Forecast.query.filter(
        Forecast.run_id == run_id,
        Forecast.units < 0
    ).count() == 0

    print("\n[PASS] Database integrity")


def benchmark_apis(app, run_id):

    endpoints = [
        "/",
        "/api/v1/dashboard",
        "/api/v1/products",
        "/api/v1/stores",
        "/api/v1/sales",
        "/api/v1/forecasts?sku_id=P001&store_id=S001",
        f"/api/v1/forecasts/runs/{run_id}",
        "/api/v1/accuracy?category=Snacks",
        "/api/v1/accuracy/holdout",
        "/api/v1/forecasts/comparison?sku_id=P001&store_id=S001",
        "/api/v1/recommendations?status=pending",
        "/api/v1/inventory",
        "/api/v1/orders",
        "/api/v1/approvals"
    ]

    print("\nAPI PERFORMANCE")
    print("-" * 70)

    with app.test_client() as client:

        for endpoint in endpoints:

            response = client.get(endpoint)
            assert response.status_code == 200, endpoint

            timings = []

            for _ in range(10):

                started = perf_counter()

                response = client.get(endpoint)

                elapsed = (
                    perf_counter() - started
                ) * 1000

                assert response.status_code == 200, endpoint

                timings.append(elapsed)

            print(
                f"{endpoint}\n"
                f"  AVG={mean(timings):.2f}ms "
                f"MIN={min(timings):.2f}ms "
                f"MAX={max(timings):.2f}ms"
            )

    print("\n[PASS] All 14 GET endpoints")


def main():

    app = create_app()

    with app.app_context():

        assert db.engine.url.database in (
            "replenishment_sprint3_dev", "replenishment_sprint3_final"
        ), "Incorrect database"

        run = get_latest_completed_run()

        assert run is not None

        run_id = run.run_id

        print("=" * 60)
        print("FINAL BACKEND VERIFICATION")
        print("=" * 60)
        print("Run ID:", run_id)

        verify_accuracy(run_id)
        verify_integrity(run_id)

    benchmark_apis(app, run_id)

    print("\nALL BACKEND CHECKS PASSED")


if __name__ == "__main__":
    main()