import argparse
import logging
import time

from app import create_app

from app.scheduling.jobs import (
    build_scheduler,
    forecast_job,
    replenishment_job
)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--run-now",
        choices=["forecast", "replenishment"]
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s"
    )

    app = create_app()

    if args.run_now == "forecast":
        forecast_job(app)
        return

    if args.run_now == "replenishment":
        replenishment_job(app)
        return

    scheduler = build_scheduler(app)

    print("=" * 55)
    print("DEMAND FORECASTING - AUTOMATED SCHEDULER")
    print("=" * 55)
    print("Timezone:", app.config["TIMEZONE"])
    print("Weekly forecast: Sunday 02:00 AM")
    print("Daily replenishment: 06:00 AM")
    print("Press Ctrl+C to stop.")

    try:
        scheduler.start()

        while True:
            time.sleep(0.5)

    except (KeyboardInterrupt, SystemExit):
        print("\nStopping scheduler...")

    finally:
        if scheduler.running:
            scheduler.shutdown(wait=True)

        print("Scheduler stopped successfully.")


if __name__ == "__main__":
    main()