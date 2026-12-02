import csv

from datetime import date, timedelta
from pathlib import Path


class FeatureBuilder:

    def __init__(self, sales_file, promotion_file, holiday_file):

        self.sales = self.read_csv(sales_file)
        self.promotions = self.read_csv(promotion_file)
        self.holidays = self.read_csv(holiday_file)

    # Read records from a CSV file
    def read_csv(self, file_path):

        with open(file_path, newline="", encoding="utf-8-sig") as file:
            return list(csv.DictReader(file))

    # Check whether promotions cover at least three days
    def get_promo_flag(self, sku_id, store_id, week_start):

        week_end = week_start + timedelta(days=6)
        promo_days = set()

        for promo in self.promotions:

            if promo["sku_id"] != sku_id:
                continue

            if promo["store_id"] != store_id:
                continue

            start = date.fromisoformat(promo["start_date"])
            end = date.fromisoformat(promo["end_date"])

            start = max(start, week_start)
            end = min(end, week_end)

            while start <= end:
                promo_days.add(start)
                start += timedelta(days=1)

        return int(len(promo_days) >= 3)

    # Check whether a holiday falls within the week
    def get_holiday_flag(self, week_start):

        week_end = week_start + timedelta(days=6)

        for holiday in self.holidays:

            holiday_date = date.fromisoformat(
                holiday["holiday_date"]
            )

            if week_start <= holiday_date <= week_end:
                return 1

        return 0

    # Calculate features using previous weekly sales
    def build_features(self):

        history = {}
        features = []

        for sale in self.sales:

            sku_id = sale["sku_id"]
            store_id = sale["store_id"]
            week_start = date.fromisoformat(sale["week_start"])

            key = (sku_id, store_id)

            if key not in history:
                history[key] = {}

            history[key][week_start] = int(sale["units"])

        for sale in self.sales:

            sku_id = sale["sku_id"]
            store_id = sale["store_id"]
            week_start = date.fromisoformat(sale["week_start"])

            weekly_units = history[(sku_id, store_id)]

            lag_1w = weekly_units.get(
                week_start - timedelta(weeks=1), 0
            )

            lag_4w = weekly_units.get(
                week_start - timedelta(weeks=4), 0
            )

            lag_52w = weekly_units.get(
                week_start - timedelta(weeks=52), 0
            )

            previous_four_weeks = []

            for week in range(1, 5):

                previous_date = week_start - timedelta(weeks=week)

                previous_four_weeks.append(
                    weekly_units.get(previous_date, 0)
                )

            rolling_mean = sum(previous_four_weeks) / 4

            features.append({
                "sku_id": sku_id,
                "store_id": store_id,
                "week_start": week_start.isoformat(),
                "units": int(sale["units"]),
                "lag_1w": lag_1w,
                "lag_4w": lag_4w,
                "lag_52w": lag_52w,
                "rolling_mean_4w": round(rolling_mean, 2),
                "week_of_year": week_start.isocalendar().week,
                "promo_flag": self.get_promo_flag(
                    sku_id, store_id, week_start
                ),
                "holiday_flag": self.get_holiday_flag(week_start)
            })

        return features

    # Save the calculated features for model training
    def save_features(self, features, output_file):

        if not features:
            raise ValueError("No sales features available")

        with open(output_file, "w", newline="", encoding="utf-8") as file:

            writer = csv.DictWriter(
                file,
                fieldnames=list(features[0].keys())
            )

            writer.writeheader()
            writer.writerows(features)


if __name__ == "__main__":

    data_folder = Path("data/sample")

    builder = FeatureBuilder(
        data_folder / "sales_history_weekly.csv",
        data_folder / "promotions.csv",
        data_folder / "holidays.csv"
    )

    features = builder.build_features()

    output_file = data_folder / "features.csv"

    builder.save_features(features, output_file)

    print("=" * 45)
    print("FEATURE ENGINEERING")
    print("=" * 45)

    print("Weekly sales records:", len(builder.sales))
    print("Feature records:", len(features))
    print("Features generated: 7")
    print("Output file:", output_file)

    print("\nSample feature record:")

    for key, value in features[-1].items():
        print(f"{key}: {value}")

    print("\nFeature engineering completed.")
