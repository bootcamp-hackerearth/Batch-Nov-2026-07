import csv
from datetime import datetime, timedelta
from app.importer import import_sales_history, aggregate_weekly

def load_feature_inputs():
    """
    Load promotion and holiday data from CSV files.
    """

    with open("data/promotions.csv", "r", newline="") as file:
        promotions = list(csv.DictReader(file))

    with open("data/holidays.csv", "r", newline="") as file:
        holidays = list(csv.DictReader(file))

    return promotions, holidays


def build_features(weekly_data, promotions=None, holidays=None):
    """
    Build weekly demand features for each SKU and store.
    """

    # Use empty lists if no promotion or holiday data is provided
    promotions = promotions or []
    holidays = holidays or []

    # Convert holiday dates into date objects
    holiday_dates = {
        datetime.strptime(item["holiday_date"], "%Y-%m-%d").date()
        for item in holidays
    }

    grouped_data = {}

    # Group records by SKU and store
    for record in weekly_data:
        key = (record["sku_id"], record["store_id"])

        if key not in grouped_data:
            grouped_data[key] = []

        grouped_data[key].append(record)

    feature_data = []

    # Calculate features separately for each SKU-store pair
    for key, records in grouped_data.items():

        # Sort records by week
        records.sort(key=lambda x: x["week_start"])

        for index, record in enumerate(records):

            # Lag features
            lag_1w = records[index - 1]["units"] if index >= 1 else 0
            lag_4w = records[index - 4]["units"] if index >= 4 else 0
            lag_52w = records[index - 52]["units"] if index >= 52 else 0

            # Average demand over the previous 4 weeks
            previous_four_weeks = records[max(0, index - 4):index]

            if previous_four_weeks:
                rolling_mean_4w = sum(
                    item["units"] for item in previous_four_weeks
                ) / len(previous_four_weeks)
            else:
                rolling_mean_4w = 0

            # ISO week number
            week_of_year = record["week_start"].isocalendar()[1]

            # Determine Monday and Sunday of the current week
            week_start = record["week_start"]
            week_end = week_start + timedelta(days=6)

            # Promotion flag
            promotion_days = set()

            for promotion in promotions:

                if (
                    promotion["sku_id"] == record["sku_id"]
                    and promotion["store_id"] == record["store_id"]
                ):
                    promo_start = datetime.strptime(
                        promotion["start_date"], "%Y-%m-%d"
                    ).date()

                    promo_end = datetime.strptime(
                        promotion["end_date"], "%Y-%m-%d"
                    ).date()

                    # Find promotion dates falling inside this week
                    overlap_start = max(week_start, promo_start)
                    overlap_end = min(week_end, promo_end)

                    if overlap_start <= overlap_end:
                        current_date = overlap_start

                        while current_date <= overlap_end:
                            promotion_days.add(current_date)
                            current_date += timedelta(days=1)

            promo_flag = 1 if len(promotion_days) >= 3 else 0

            # Holiday flag
            holiday_flag = 1 if any(
                week_start <= holiday <= week_end
                for holiday in holiday_dates
            ) else 0

            # Create feature record
            feature_record = record.copy()

            feature_record["lag_1w"] = lag_1w
            feature_record["lag_4w"] = lag_4w
            feature_record["lag_52w"] = lag_52w
            feature_record["rolling_mean_4w"] = rolling_mean_4w
            feature_record["week_of_year"] = week_of_year
            feature_record["promo_flag"] = promo_flag
            feature_record["holiday_flag"] = holiday_flag

            feature_data.append(feature_record)

    return feature_data


def generate_feature_data(sales_file="data/sales.csv"):
    """
    Import sales, aggregate weekly data and generate all features.
    """

    # Step 1: Import daily sales
    sales, rejected_rows = import_sales_history(sales_file)

    # Step 2: Aggregate daily sales into weekly data
    weekly_data = aggregate_weekly(sales)

    # Step 3: Load promotion and holiday data
    promotions, holidays = load_feature_inputs()

    # Step 4: Generate all features
    feature_data = build_features(
        weekly_data,
        promotions,
        holidays
    )

    return feature_data, rejected_rows

def save_features_to_csv(feature_data, file_path="data/features.csv"):
    """
    Save generated feature records into a CSV file.
    """

    if not feature_data:
        print("No feature data available to save.")
        return

    fieldnames = feature_data[0].keys()

    with open(file_path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)

        writer.writeheader()
        writer.writerows(feature_data)

    print(f"Feature data saved successfully: {file_path}")
