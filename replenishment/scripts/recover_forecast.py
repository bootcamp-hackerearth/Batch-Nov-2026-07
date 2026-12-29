import argparse

from sqlalchemy import delete

from app import create_app
from app.extensions import db

from app.db_models import (
    Forecast,
    ForecastRun,
    ForecastEvaluation,
    ForecastComparison
)


def recover_forecast(run_id):

    try:
        run = ForecastRun.query.filter_by(
            run_id=run_id,
            status="running",
            active_slot=1
        ).with_for_update().first()

        if run is None:
            db.session.rollback()

            return {
                "recovered": False,
                "message": "No matching running forecast"
            }

        for model in (
            ForecastComparison,
            ForecastEvaluation,
            Forecast
        ):
            db.session.execute(
                delete(model).where(
                    model.run_id == run_id
                )
            )

        run.status = "failed"
        run.active_slot = None

        db.session.commit()

        return {
            "recovered": True,
            "run_id": run_id,
            "status": "failed"
        }

    except Exception:
        db.session.rollback()
        raise


def main():

    parser = argparse.ArgumentParser(
        description="Recover an abandoned forecast run"
    )

    parser.add_argument(
        "--run-id",
        required=True
    )

    parser.add_argument(
        "--confirm-workers-stopped",
        action="store_true"
    )

    args = parser.parse_args()

    if not args.confirm_workers_stopped:
        parser.error(
            "Stop all forecast workers and confirm "
            "using --confirm-workers-stopped"
        )

    app = create_app()

    with app.app_context():

        print("Database:", db.engine.url.database)

        result = recover_forecast(
            args.run_id
        )

        print(result)


if __name__ == "__main__":
    main()