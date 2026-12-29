import csv
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from sqlalchemy import insert, func

from app import create_app
from app.extensions import db
from app.db_models import (
    SKU, Store, SalesDaily, SalesWeekly,
    Inventory, Promotion, Holiday
)

DATA = Path("data/generated")
BATCH_SIZE = 2000


def read_csv(filename):
    with (DATA / filename).open(
        encoding="utf-8", newline=""
    ) as file:
        return list(csv.DictReader(file))


def bulk_insert(model, rows):
    for start in range(0, len(rows), BATCH_SIZE):
        batch = rows[start:start + BATCH_SIZE]
        db.session.execute(insert(model), batch)


def import_dataset():
    # Prevent accidental duplicate imports.
    models = [
        SKU, Store, SalesDaily, SalesWeekly,
        Inventory, Promotion, Holiday
    ]

    if any(db.session.query(m).first() is not None for m in models):
        raise RuntimeError(
            "Database already contains data. Import cancelled."
        )

    try:
        products = read_csv("sku.csv")

        for row in products:
            for key in ("case_pack", "moq", "lead_time_days"):
                row[key] = int(row[key])

            row["unit_cost"] = Decimal(row["unit_cost"])

        bulk_insert(SKU, products)
        print(f"Products imported: {len(products)}")

        stores = read_csv("store.csv")
        bulk_insert(Store, stores)
        print(f"Stores imported: {len(stores)}")

        inventory = read_csv("inventory.csv")

        for row in inventory:
            row["on_hand"] = int(row["on_hand"])
            row["on_order"] = int(row["on_order"])

        bulk_insert(Inventory, inventory)
        print(f"Inventory imported: {len(inventory)}")

        holidays = read_csv("holiday.csv")

        for row in holidays:
            row["holiday_date"] = date.fromisoformat(
                row["holiday_date"]
            )

        bulk_insert(Holiday, holidays)

        holiday_dates = {
            row["holiday_date"] for row in holidays
        }

        print(f"Holidays imported: {len(holidays)}")

        promotions = read_csv("promotion.csv")
        promo_dates = set()

        for row in promotions:
            row["start_date"] = date.fromisoformat(
                row["start_date"]
            )
            row["end_date"] = date.fromisoformat(
                row["end_date"]
            )

            current = row["start_date"]

            while current <= row["end_date"]:
                promo_dates.add((
                    row["sku_id"],
                    row["store_id"],
                    current
                ))
                current += timedelta(days=1)

        bulk_insert(Promotion, promotions)
        print(f"Promotions imported: {len(promotions)}")

        daily_sales = read_csv("sales.csv")

        weekly = defaultdict(lambda: {
            "units": 0,
            "net_sales": Decimal("0.00"),
            "promo_flag": False,
            "holiday_flag": False
        })

        for row in daily_sales:
            row["sale_date"] = date.fromisoformat(
                row["sale_date"]
            )
            row["units"] = int(row["units"])
            row["net_sales"] = Decimal(row["net_sales"])

            day = row["sale_date"]
            sku = row["sku_id"]
            store = row["store_id"]

            monday = day - timedelta(days=day.weekday())

            key = (sku, store, monday)
            record = weekly[key]

            record["units"] += row["units"]
            record["net_sales"] += row["net_sales"]

        bulk_insert(SalesDaily, daily_sales)
        print(f"Daily sales imported: {len(daily_sales):,}")

        weekly_rows = []

        for (sku, store, monday), values in weekly.items():
            days = [monday + timedelta(days=i) for i in range(7)]
            values["promo_flag"] = sum(
                (sku, store, day) in promo_dates for day in days
            ) >= 3
            values["holiday_flag"] = any(day in holiday_dates for day in days)
            weekly_rows.append({
                "sku_id": sku,
                "store_id": store,
                "week_start": monday,
                **values
            })

        bulk_insert(SalesWeekly, weekly_rows)

        print(f"Weekly sales generated: {len(weekly_rows):,}")

        daily_units = db.session.query(
            func.sum(SalesDaily.units)
        ).scalar()

        weekly_units = db.session.query(
            func.sum(SalesWeekly.units)
        ).scalar()

        daily_revenue = db.session.query(
            func.sum(SalesDaily.net_sales)
        ).scalar()

        weekly_revenue = db.session.query(
            func.sum(SalesWeekly.net_sales)
        ).scalar()

        if daily_units != weekly_units:
            raise ValueError("Sales units mismatch")

        if daily_revenue != weekly_revenue:
            raise ValueError("Sales revenue mismatch")

        db.session.commit()

        print("\nTotal units:", daily_units)
        print("Total revenue:", daily_revenue)
        print("Aggregation verification: PASSED")
        print("Dataset imported successfully.")

    except Exception:
        db.session.rollback()
        raise


if __name__ == "__main__":
    app = create_app()

    with app.app_context():
        if db.engine.url.database not in ("replenishment_sprint3_dev", "replenishment_sprint3_final"):
            raise RuntimeError(
                "Incorrect database. Check your .env file."
            )

        import_dataset()