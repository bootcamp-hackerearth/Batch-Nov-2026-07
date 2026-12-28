
import math
import random
from datetime import date, timedelta

from app import create_app
from app.extensions import db
from app.models import SKU, Store, SalesWeekly


app = create_app()
random.seed(42)

TOTAL_WEEKS = 164
LATEST_WEEK = date(2026, 12, 28)

START_WEEK = LATEST_WEEK - timedelta(
    weeks=TOTAL_WEEKS - 1
)


with app.app_context():

    # Protect the original project database
    if db.engine.url.database != "replenishment_schema_test":
        raise RuntimeError(
            "This script must run only in the test database"
        )

    categories = [
        "Grocery",
        "Electronics",
        "Personal Care"
    ]

    skus = []
    stores = []

    # Create 10 sample products
    for index in range(10):

        sku_id = f"ML-SKU{index + 1:03d}"

        sku = db.session.get(SKU, sku_id)

        if sku is None:

            sku = SKU(
                sku_id=sku_id,
                product_name=f"ML Sample Product {index + 1}",
                category=categories[index % 3],
                case_pack=6,
                moq=12,
                lead_time_days=7,
                unit_cost=100 + index * 50
            )

            db.session.add(sku)

        skus.append(sku)

    # Create 5 sample stores
    for index in range(5):

        store_id = f"ML-STORE{index + 1:03d}"

        store = db.session.get(Store, store_id)

        if store is None:

            store = Store(
                store_id=store_id,
                store_name=f"ML Sample Store {index + 1}",
                format="standard",
                region="South"
            )

            db.session.add(store)

        stores.append(store)

    db.session.commit()

    existing_keys = {
        (record.sku_id, record.store_id, record.week_start)
        for record in SalesWeekly.query.all()
    }

    inserted_count = 0
    skipped_count = 0

    for sku_index, sku in enumerate(skus):

        for store_index, store in enumerate(stores):

            for week_index in range(TOTAL_WEEKS):

                week_start = START_WEEK + timedelta(
                    weeks=week_index
                )

                key = (
                    sku.sku_id,
                    store.store_id,
                    week_start
                )

                # Base demand
                base_demand = (
                    30
                    + sku_index * 5
                    + store_index * 3
                )

                # Annual seasonal demand
                seasonality = 10 * math.sin(
                    2 * math.pi * week_index / 52
                )

                # Gradual demand growth
                trend = week_index * 0.15

                # Random demand variation
                noise = random.randint(-5, 5)

                units = max(
                    0,
                    round(
                        base_demand
                        + seasonality
                        + trend
                        + noise
                    )
                )

                # Do not overwrite existing records
                if key in existing_keys:
                    skipped_count += 1
                    continue

                record = SalesWeekly(
                    sku_id=sku.sku_id,
                    store_id=store.store_id,
                    week_start=week_start,
                    units=units,
                    net_sales=sku.unit_cost * units,
                    promo_flag=False,
                    holiday_flag=False
                )

                db.session.add(record)

                inserted_count += 1

    db.session.commit()

    print("ML sample data generation completed!")
    print("Database:", db.engine.url.database)
    print("Start week:", START_WEEK)
    print("Latest week:", LATEST_WEEK)
    print("Historical weeks:", TOTAL_WEEKS)
    print("Sample SKUs:", len(skus))
    print("Sample stores:", len(stores))
    print("New records inserted:", inserted_count)
    print("Existing records skipped:", skipped_count)
