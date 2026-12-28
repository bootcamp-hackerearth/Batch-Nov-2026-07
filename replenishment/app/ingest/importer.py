
import csv
from io import StringIO
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from flask import current_app
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import SalesWeekly, SKU, Store


REQUIRED_COLUMNS = [
    "sku_id",
    "store_id",
    "sale_date",
    "units",
    "net_sales"
]

MAX_UNITS = 2147483647
MAX_NET_SALES = Decimal("9999999999.99")


def import_sales_csv(file):
    rows_loaded = 0
    rows_rejected = 0
    reasons = []
    weekly_sales = {}

    # Read and validate CSV encoding
    try:
        content = file.stream.read().decode("utf-8-sig")

        reader = csv.DictReader(
            StringIO(content, newline=""),
            strict=True
        )

        if reader.fieldnames != REQUIRED_COLUMNS:
            return {
                "error": "Invalid CSV headers",
                "expected_columns": REQUIRED_COLUMNS
            }, 400

        rows = list(reader)

    except UnicodeDecodeError:
        return {
            "error": "CSV file must use UTF-8 encoding"
        }, 400

    except csv.Error:
        return {
            "error": "Malformed CSV file"
        }, 400

    # Get existing SKU and store IDs
    valid_skus = {sku.sku_id for sku in SKU.query.all()}
    valid_stores = {store.store_id for store in Store.query.all()}

    for row_number, row in enumerate(rows, start=2):
        try:
            # Reject missing or extra columns
            if None in row or any(
                row.get(column) is None
                for column in REQUIRED_COLUMNS
            ):
                raise ValueError("invalid number of columns")

            sku_id = row["sku_id"].strip()
            store_id = row["store_id"].strip()

            if not sku_id or not store_id:
                raise ValueError("missing SKU or store ID")

            if sku_id not in valid_skus:
                raise ValueError("unknown SKU ID")

            if store_id not in valid_stores:
                raise ValueError("unknown store ID")

            sale_date = datetime.strptime(
                row["sale_date"].strip(),
                "%Y-%m-%d"
            ).date()

            # Convert sale date to Monday of the same week
            week_start = sale_date - timedelta(
                days=sale_date.weekday()
            )

            units = int(row["units"].strip())
            net_sales = Decimal(row["net_sales"].strip())

            if units < 0:
                raise ValueError("negative units")

            if not net_sales.is_finite():
                raise ValueError("net_sales must be a finite number")

            if net_sales < 0:
                raise ValueError("negative net_sales")

            if units > MAX_UNITS:
                raise ValueError("units exceed allowed limit")

            if net_sales > MAX_NET_SALES:
                raise ValueError("net_sales exceeds allowed limit")

            net_sales = net_sales.quantize(Decimal("0.01"))

            key = (sku_id, store_id, week_start)

            existing = weekly_sales.get(
                key,
                {
                    "units": 0,
                    "net_sales": Decimal("0.00")
                }
            )

            total_units = existing["units"] + units
            total_sales = existing["net_sales"] + net_sales

            if total_units > MAX_UNITS:
                raise ValueError("weekly units exceed allowed limit")

            if total_sales > MAX_NET_SALES:
                raise ValueError("weekly net_sales exceeds allowed limit")

            weekly_sales[key] = {
                "units": total_units,
                "net_sales": total_sales
            }

            rows_loaded += 1

        except (ValueError, TypeError, InvalidOperation) as error:
            rows_rejected += 1
            reasons.append(f"Row {row_number}: {error}")

    try:
        for (sku_id, store_id, week_start), values in weekly_sales.items():

            sales_record = db.session.get(
                SalesWeekly,
                (sku_id, store_id, week_start)
            )

            if sales_record is None:
                sales_record = SalesWeekly(
                    sku_id=sku_id,
                    store_id=store_id,
                    week_start=week_start,
                    units=values["units"],
                    net_sales=values["net_sales"],
                    promo_flag=False,
                    holiday_flag=False
                )

                db.session.add(sales_record)

            else:
                # Replace weekly totals without duplicating sales
                sales_record.units = values["units"]
                sales_record.net_sales = values["net_sales"]

        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Sales import failed")

        return {
            "error": "Unable to save sales records"
        }, 500

    return {
        "rows_loaded": rows_loaded,
        "rows_rejected": rows_rejected,
        "reasons": reasons
    }, 200
