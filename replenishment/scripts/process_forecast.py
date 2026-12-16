from app import create_app
from app.forecasting.engine import process_queued_run


def main():

    app = create_app()

    with app.app_context():

        print("=" * 50)
        print("DEMAND FORECASTING - RUN PROCESSOR")
        print("=" * 50)

        result = process_queued_run()

        if result is None:

            print("No queued forecast run available.")

        else:

            print("Run ID:", result["run_id"])
            print("Status:", result["status"])
            print(
                "Forecast records created:",
                result["records_created"]
            )

        print("=" * 50)


if __name__ == "__main__":
    main()