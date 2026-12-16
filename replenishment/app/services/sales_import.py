import csv
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from typing import TextIO

from sqlalchemy import select

from app.db.models import SalesWeekly
from app.extensions import database


EXPECTED_HEADERS = [
    "sku_id",
    "store_id",
    "sale_date",
    "units",
    "net_sales",
]


def import_sales(file: TextIO) -> dict:
    """Import daily sales from CSV and aggregate them into weekly records."""

    reader = csv.DictReader(file)

    if reader.fieldnames != EXPECTED_HEADERS:
        raise ValueError("Invalid CSV header")

    weekly_sales = defaultdict(
        lambda: {"units": 0, "net_sales": Decimal("0.00")}
    )

    rows_loaded = 0
    rows_rejected = 0
    reasons = []

    for row_number, row in enumerate(reader, start=2):
        try:
            sku_id = row["sku_id"]
            store_id = row["store_id"]
            sale_date = date.fromisoformat(row["sale_date"])
            units = int(row["units"])
            net_sales = Decimal(row["net_sales"])

            if units < 0:
                raise ValueError("Negative units are not allowed")

            if not net_sales.is_finite():
                raise ValueError("Invalid net_sales value")

            week_start = sale_date - timedelta(days=sale_date.weekday())

            key = (sku_id, store_id, week_start)

            weekly_sales[key]["units"] += units
            weekly_sales[key]["net_sales"] += net_sales

            rows_loaded += 1

        except (ValueError, InvalidOperation, TypeError) as exc:
            rows_rejected += 1
            reasons.append(f"Row {row_number}: {exc}")

    try:
        for (sku_id, store_id, week_start), values in weekly_sales.items():

            existing = database.session.execute(
                select(SalesWeekly).where(
                    SalesWeekly.sku_id == sku_id,
                    SalesWeekly.store_id == store_id,
                    SalesWeekly.week_start == week_start,
                )
            ).scalar_one_or_none()

            if existing:
                existing.units += values["units"]
                existing.net_sales += values["net_sales"]
            else:
                record = SalesWeekly(
                    sku_id=sku_id,
                    store_id=store_id,
                    week_start=week_start,
                    units=values["units"],
                    net_sales=values["net_sales"],
                    promo_flag=False,
                    holiday_flag=False,
                )
                database.session.add(record)

        database.session.commit()

    except Exception:
        database.session.rollback()
        raise

    return {
        "rows_loaded": rows_loaded,
        "rows_rejected": rows_rejected,
        "reasons": reasons,
    }