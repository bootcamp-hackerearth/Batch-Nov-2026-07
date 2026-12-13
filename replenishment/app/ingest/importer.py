
import csv
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from app.extensions import db
from app.models import SalesWeekly, SKU, Store


REQUIRED_COLUMNS = [
    "sku_id",
    "store_id",
    "sale_date",
    "units",
    "net_sales"
]


def import_sales_csv(file):
    rows_loaded = 0
    rows_rejected = 0
    reasons = []
    weekly_sales = {}

    reader = csv.DictReader(
        file.stream.read().decode("utf-8-sig").splitlines()
    )

    if reader.fieldnames != REQUIRED_COLUMNS:
        return {
            "error": "Invalid CSV headers",
            "expected_columns": REQUIRED_COLUMNS
        }, 400

    # Get existing SKU and store IDs
    valid_skus = {sku.sku_id for sku in SKU.query.all()}
    valid_stores = {store.store_id for store in Store.query.all()}

    for row_number, row in enumerate(reader, start=2):
        try:
            sku_id = row["sku_id"].strip()
            store_id = row["store_id"].strip()

            if not sku_id or not store_id:
                raise ValueError("missing SKU or store ID")

            if sku_id not in valid_skus:
                raise ValueError("unknown SKU ID")

            if store_id not in valid_stores:
                raise ValueError("unknown store ID")

            sale_date = datetime.strptime(
                row["sale_date"].strip(), "%Y-%m-%d"
            ).date()

            week_start = sale_date - timedelta(
                days=sale_date.weekday()
            )

            units = int(row["units"])
            net_sales = Decimal(row["net_sales"])

            if units < 0:
                raise ValueError("negative units")

            if net_sales < 0:
                raise ValueError("negative net_sales")

            key = (sku_id, store_id, week_start)

            if key not in weekly_sales:
                weekly_sales[key] = {
                    "units": 0,
                    "net_sales": Decimal("0.00")
                }

            weekly_sales[key]["units"] += units
            weekly_sales[key]["net_sales"] += net_sales

            rows_loaded += 1

        except (ValueError, TypeError, InvalidOperation) as error:
            rows_rejected += 1
            reasons.append(f"Row {row_number}: {error}")

    try:
        for (sku_id, store_id, week_start), values in weekly_sales.items():

            sales_record = SalesWeekly(
                sku_id=sku_id,
                store_id=store_id,
                week_start=week_start,
                units=values["units"],
                net_sales=values["net_sales"],
                promo_flag=False,
                holiday_flag=False
            )

            db.session.merge(sales_record)

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return {
        "rows_loaded": rows_loaded,
        "rows_rejected": rows_rejected,
        "reasons": reasons
    }, 200
