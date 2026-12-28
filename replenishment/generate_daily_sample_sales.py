from datetime import timedelta
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.models import SKU, Store, Forecast, SalesDaily
from app.services.replenishment import get_latest_forecasts


app = create_app()

with app.app_context():

    # Prevent accidental modification of original database
    if db.engine.url.database != "replenishment_schema_test":
        raise RuntimeError(
            "This script must use the test database"
        )

    sku_id = "ML-SKU001"
    store_id = "ML-STORE001"

    sku = db.session.get(SKU, sku_id)
    store = db.session.get(Store, store_id)

    if sku is None or store is None:
        raise RuntimeError("ML sample SKU or store not found")

    forecasts = get_latest_forecasts(sku_id, store_id)

    forecast_start = forecasts[0].week_start
    start_date = forecast_start - timedelta(days=56)

    inserted = 0
    skipped = 0

    daily_pattern = [8, 10, 12, 9, 14, 16, 11]

    for offset in range(56):

        sale_date = start_date + timedelta(days=offset)

        existing = db.session.get(
            SalesDaily,
            (sku_id, store_id, sale_date)
        )

        if existing is not None:
            skipped += 1
            continue

        units = daily_pattern[offset % 7]

        record = SalesDaily(
            sku_id=sku_id,
            store_id=store_id,
            sale_date=sale_date,
            units=units,
            net_sales=Decimal(units) * sku.unit_cost
        )

        db.session.add(record)
        inserted += 1

    db.session.commit()

    print("Database:", db.engine.url.database)
    print("SKU:", sku_id)
    print("Store:", store_id)
    print("Start date:", start_date)
    print("End date:", forecast_start - timedelta(days=1))
    print("Daily records inserted:", inserted)
    print("Existing records skipped:", skipped)