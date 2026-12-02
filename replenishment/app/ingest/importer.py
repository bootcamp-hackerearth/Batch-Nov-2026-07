import csv
import argparse

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

from app.entities import WeeklySales


REQUIRED_COLUMNS = [
    "sku_id",
    "store_id",
    "sale_date",
    "units",
    "net_sales"
]


# Read and validate daily sales records
def import_sales(file_path: str | Path) -> tuple[list[dict], list[dict]]:

    sales = []
    rejected = []

    with open(file_path, newline="", encoding="utf-8-sig") as file:

        reader = csv.DictReader(file)

        if reader.fieldnames != REQUIRED_COLUMNS:
            raise ValueError("Invalid CSV header")

        for row_number, row in enumerate(reader, start=2):

            try:
                sku_id = row["sku_id"].strip()
                store_id = row["store_id"].strip()

                if not sku_id or not store_id:
                    raise ValueError("Missing SKU ID or Store ID")

                sale_date = date.fromisoformat(row["sale_date"])
                units = int(row["units"])

                if units < 0:
                    raise ValueError("negative units")

                net_sales = Decimal(row["net_sales"])

                if not net_sales.is_finite():
                    raise ValueError("Invalid net sales")

                sales.append({
                    "sku_id": sku_id,
                    "store_id": store_id,
                    "sale_date": sale_date,
                    "units": units,
                    "net_sales": net_sales
                })

            except (ValueError, InvalidOperation,
                    TypeError, AttributeError) as error:

                rejected.append({
                    "row": row_number,
                    "reason": str(error)
                })

    return sales, rejected


# Group daily sales into weekly sales
def aggregate_weekly(sales: list[dict]) -> list[WeeklySales]:

    weekly_data = {}

    for sale in sales:

        sale_date = sale["sale_date"]

        week_start = sale_date - timedelta(
            days=sale_date.weekday()
        )

        key = (
            sale["sku_id"],
            sale["store_id"],
            week_start
        )

        if key not in weekly_data:
            weekly_data[key] = {
                "units": 0,
                "net_sales": Decimal("0.00")
            }

        weekly_data[key]["units"] += sale["units"]
        weekly_data[key]["net_sales"] += sale["net_sales"]

    weekly_sales = []

    for key, values in sorted(weekly_data.items()):

        sku_id, store_id, week_start = key

        weekly_sales.append(
            WeeklySales(
                sku_id=sku_id,
                store_id=store_id,
                week_start=week_start,
                units=values["units"],
                net_sales=values["net_sales"]
            )
        )

    return weekly_sales


# Save weekly sales to a CSV file
def save_weekly_sales(
    weekly_sales: list[WeeklySales],
    output_path: str | Path
) -> None:

    with open(output_path, "w", newline="", encoding="utf-8") as file:

        writer = csv.writer(file)

        writer.writerow([
            "sku_id",
            "store_id",
            "week_start",
            "units",
            "net_sales",
            "promo_flag",
            "holiday_flag"
        ])

        for sale in weekly_sales:

            writer.writerow([
                sale.sku_id,
                sale.store_id,
                sale.week_start.isoformat(),
                sale.units,
                f"{sale.net_sales:.2f}",
                int(sale.promo_flag),
                int(sale.holiday_flag)
            ])


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Import daily sales history"
    )

    parser.add_argument(
        "--input",
        default="data/sample/sales_daily_sample.csv"
    )

    parser.add_argument(
        "--output",
        default="data/sample/sales_weekly.csv"
    )

    args = parser.parse_args()

    print("=" * 45)
    print("SALES HISTORY IMPORTER")
    print("=" * 45)

    sales, rejected = import_sales(args.input)

    weekly_sales = aggregate_weekly(sales)

    save_weekly_sales(weekly_sales, args.output)

    print("Input file:", args.input)
    print("Rows loaded:", len(sales))
    print("Rows rejected:", len(rejected))
    print("Weekly records:", len(weekly_sales))

    for row in rejected:
        print(f"Row {row['row']}: {row['reason']}")

    print("Output file:", args.output)
    print("Sales import completed.")
