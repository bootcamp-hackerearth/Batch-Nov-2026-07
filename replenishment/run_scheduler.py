
import argparse
import logging

from app import create_app
from app.scheduler.scheduler import create_scheduler
from app.scheduler.jobs import (
    run_forecast_job,
    run_replenishment_job
)


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s"
    )

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--job",
        choices=["forecast", "replenishment"]
    )

    args = parser.parse_args()

    app = create_app()

    if args.job == "forecast":
        run_forecast_job(app)
        return

    if args.job == "replenishment":
        print(run_replenishment_job(app))
        return

    scheduler = create_scheduler(app)

    print("Scheduler started")
    print("Timezone:", app.config["TIMEZONE"])
    print("Forecast: Sunday 02:00 AM")
    print("Replenishment: Daily 06:00 AM")

    try:
        scheduler.start()

    except (KeyboardInterrupt, SystemExit):
        print("Scheduler stopped")


if __name__ == "__main__":
    main()
