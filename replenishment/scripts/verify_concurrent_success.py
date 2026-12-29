from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import perf_counter

from app import create_app
from app.extensions import db

from app.db_models import (
    ForecastRun,
    Forecast,
    ForecastEvaluation,
    ForecastComparison
)

from app.forecasting.engine import (
    process_queued_run
)


def main():

    app = create_app()

    with app.app_context():

        if db.engine.url.database != (
            "replenishment_sprint3_dev"
        ):
            raise RuntimeError(
                "Incorrect database"
            )

        if ForecastRun.query.filter_by(
            active_slot=1
        ).first():
            raise RuntimeError(
                "Another forecast is active"
            )

        run = ForecastRun(
            horizon_weeks=8,
            status="queued",
            active_slot=1
        )

        db.session.add(run)
        db.session.commit()

        run_id = run.run_id

    barrier = Barrier(2)

    def worker():

        with app.app_context():

            barrier.wait(timeout=15)

            return process_queued_run()

    started = perf_counter()

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        futures = [
            executor.submit(worker)
            for _ in range(2)
        ]

        results = [
            future.result(timeout=180)
            for future in futures
        ]

    elapsed = perf_counter() - started

    completed = [
        result for result in results
        if result is not None
    ]

    assert len(completed) == 1, results
    assert results.count(None) == 1, results

    assert completed[0]["run_id"] == run_id
    assert completed[0]["status"] == "completed"

    with app.app_context():

        run = db.session.get(
            ForecastRun,
            run_id
        )

        forecasts = Forecast.query.filter_by(
            run_id=run_id
        ).count()

        evaluations = (
            ForecastEvaluation.query.filter_by(
                run_id=run_id
            ).count()
        )

        comparisons = (
            ForecastComparison.query.filter_by(
                run_id=run_id
            ).count()
        )

        assert run.status == "completed"
        assert run.active_slot is None

        assert forecasts == 960
        assert evaluations == 8
        assert comparisons == 912

    print("=" * 55)
    print("CONCURRENT FORECAST SUCCESS VERIFICATION")
    print("=" * 55)

    print("Run ID:", run_id)
    print("Worker results:", results)
    print("Successful workers:", len(completed))
    print("Skipped workers:", results.count(None))
    print("Forecast records:", forecasts)
    print("Category evaluations:", evaluations)
    print("Historical comparisons:", comparisons)
    print(f"Execution time: {elapsed:.2f} seconds")

    print("[PASS] Concurrent successful processing")


if __name__ == "__main__":
    main()