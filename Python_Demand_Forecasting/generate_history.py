
import csv
from datetime import date, timedelta
from pathlib import Path


SALES_FILE = Path("data/sales.csv")

PRODUCTS = {
    "P101": 65.50,
    "P102": 30.00,
    "P103": 10.00,
    "P104": 150.00,
    "P105": 45.00
}

STORES = {
    "S001": 1.0,
    "S002": 1.2
}

BASE_DEMAND = {
    "P101": 25,
    "P102": 40,
    "P103": 10,
    "P104": 18,
    "P105": 30
}


def generate_history():

    existing_rows = []

    # Preserve existing sales records
    with open(SALES_FILE, "r", newline="") as file:
        reader = csv.DictReader(file)
        existing_rows = list(reader)

    # Generate 60 weeks of historical data
    end_date = date(2026, 11, 1)
    start_date = end_date - timedelta(days=419)

    generated_rows = []

    current_date = start_date

    while current_date <= end_date:

        for product_index, (sku, price) in enumerate(
            PRODUCTS.items()
        ):

            for store_index, (store, store_factor) in enumerate(
                STORES.items()
            ):

                base = BASE_DEMAND[sku]

                # Weekend demand variation
                weekday_factor = (
                    1.25 if current_date.weekday() >= 5 else 1.0
                )

                # Small seasonal variation
                seasonal_factor = (
                    1 + 0.10 * (
                        (current_date.isocalendar().week % 4) / 4
                    )
                )

                # Deterministic daily variation
                variation = (
                    (current_date.day + product_index * 3
                     + store_index * 5) % 7
                ) - 3

                units = round(
                    base * store_factor
                    * weekday_factor
                    * seasonal_factor
                    + variation
                )

                units = max(0, units)

                net_sales = round(units * price, 2)

                generated_rows.append({
                    "sku_id": sku,
                    "store_id": store,
                    "sale_date": current_date.isoformat(),
                    "units": units,
                    "net_sales": net_sales
                })

        current_date += timedelta(days=1)

    # Keep generated history and all existing records
    all_rows = generated_rows + existing_rows

    with open(SALES_FILE, "w", newline="") as file:

        fieldnames = [
            "sku_id",
            "store_id",
            "sale_date",
            "units",
            "net_sales"
        ]

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(all_rows)

    print("Historical sales generated successfully!")
    print("Generated records:", len(generated_rows))
    print("Existing records preserved:", len(existing_rows))
    print("Total records:", len(all_rows))
    print("Start date:", start_date)
    print("End date:", end_date)


if __name__ == "__main__":
    generate_history()
