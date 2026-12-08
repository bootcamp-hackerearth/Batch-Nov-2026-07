import csv
from datetime import datetime, timedelta

REQUIRED_COLUMNS = {
    "sku_id",
    "store_id",
    "sale_date",
    "units",
    "net_sales"
}


def import_sales_history(file_path):
    """
    Import and validate daily sales history from a CSV file.
    """

    sales = []
    rejected_rows = []

    with open(file_path, "r", newline="") as file:
        reader = csv.DictReader(file)

        # Validate required columns
        if not reader.fieldnames:
            raise ValueError("CSV file has no header.")

        missing_columns = REQUIRED_COLUMNS - set(reader.fieldnames)

        if missing_columns:
            raise ValueError(
                f"Missing required columns: {sorted(missing_columns)}"
            )

        for row_number, row in enumerate(reader, start=2):

            try:
                # Validate date
                sale_date = datetime.strptime(
                    row["sale_date"],
                    "%Y-%m-%d"
                ).date()

                # Validate units
                units = int(row["units"])

                if units < 0:
                    rejected_rows.append({
                        "row": row_number,
                        "reason": "negative units"
                    })
                    continue

                # Validate net sales
                net_sales = float(row["net_sales"])

                sales.append({
                    "sku_id": row["sku_id"],
                    "store_id": row["store_id"],
                    "sale_date": sale_date,
                    "units": units,
                    "net_sales": net_sales
                })

            except ValueError as error:
                rejected_rows.append({
                    "row": row_number,
                    "reason": str(error)
                })

    return sales, rejected_rows

def aggregate_weekly(sales):
    """
    Aggregate daily sales into ISO weeks starting on Monday.
    """

    weekly_data = {}

    for record in sales:

        sale_date = record["sale_date"]

        # Monday of the current ISO week
        week_start = sale_date - timedelta(
            days=sale_date.weekday()
        )

        key = (
            record["sku_id"],
            record["store_id"],
            week_start
        )

        if key not in weekly_data:
            weekly_data[key] = {
                "sku_id": record["sku_id"],
                "store_id": record["store_id"],
                "week_start": week_start,
                "units": 0,
                "net_sales": 0.0
            }

        weekly_data[key]["units"] += record["units"]
        weekly_data[key]["net_sales"] += record["net_sales"]

    return list(weekly_data.values())