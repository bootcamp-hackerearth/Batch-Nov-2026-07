import csv

from datetime import date, timedelta
from pathlib import Path

from app.models.baseline import seasonal_naive_baseline


def generate_baseline_forecasts(input_file, output_file):

    history = {}

    # Group historical sales by product and store
    with open(input_file, newline="", encoding="utf-8") as file:

        reader = csv.DictReader(file)

        for row in reader:

            key = (row["sku_id"], row["store_id"])
            week_start = date.fromisoformat(row["week_start"])

            if key not in history:
                history[key] = {}

            history[key][week_start] = int(row["units"])

    latest_week = max(
        max(weekly_sales)
        for weekly_sales in history.values()
    )

    forecasts = []
    skipped = 0

    for key, weekly_sales in sorted(history.items()):

        sku_id, store_id = key

        # New products will be handled separately in F-09
        if len(weekly_sales) < 8:
            skipped += 1
            continue

        forecast_history = weekly_sales.copy()

        # Generate forecasts for the next eight weeks
        for week in range(1, 9):

            target_week = latest_week + timedelta(weeks=week)

            predicted_units = seasonal_naive_baseline(
                forecast_history,
                target_week
            )

            predicted_units = round(predicted_units, 2)

            forecasts.append({
                "sku_id": sku_id,
                "store_id": store_id,
                "week_start": target_week.isoformat(),
                "model": "baseline",
                "units": predicted_units,
                "provisional": 0
            })

            forecast_history[target_week] = predicted_units

    with open(output_file, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "sku_id",
                "store_id",
                "week_start",
                "model",
                "units",
                "provisional"
            ]
        )

        writer.writeheader()
        writer.writerows(forecasts)

    return forecasts, skipped


if __name__ == "__main__":

    data_folder = Path("data/sample")

    forecasts, skipped = generate_baseline_forecasts(
        data_folder / "sales_history_weekly.csv",
        data_folder / "baseline_forecasts.csv"
    )

    print("=" * 45)
    print("SEASONAL NAIVE BASELINE FORECAST")
    print("=" * 45)

    print("Forecast horizon: 8 weeks")
    print("Forecast records:", len(forecasts))
    print("New SKU-store combinations skipped:", skipped)

    print("\nSample forecasts:")

    for forecast in forecasts[:8]:

        print(
            forecast["sku_id"],
            forecast["store_id"],
            forecast["week_start"],
            forecast["units"]
        )

    print("\nOutput: data/sample/baseline_forecasts.csv")
    print("Baseline forecasting completed.")
