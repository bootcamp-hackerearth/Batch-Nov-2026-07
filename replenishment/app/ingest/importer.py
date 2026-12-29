import csv
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from io import StringIO

from sqlalchemy import func
from app.forecasting.calendar import promotion_flag

from app.extensions import db
from app.db_models import (
    SKU, Store, SalesDaily, SalesWeekly,
    Promotion, Holiday
)


EXPECTED_HEADER = [
    "sku_id",
    "store_id",
    "sale_date",
    "units",
    "net_sales"
]

MAX_UNITS = 2147483647
MAX_SALES = Decimal("9999999999.99")


def validate_row(row):
    if None in row or any(
        value is None for value in row.values()
    ):
        raise ValueError("Invalid number of columns")

    sku_id = row["sku_id"].strip()
    store_id = row["store_id"].strip()

    try:
        sale_date = date.fromisoformat(
            row["sale_date"].strip()
        )
    except ValueError:
        raise ValueError("Invalid sale date")

    try:
        units = int(row["units"])
    except ValueError:
        raise ValueError("Units must be an integer")

    try:
        net_sales = Decimal(row["net_sales"])
    except InvalidOperation:
        raise ValueError("Invalid net sales")

    if units < 0:
        raise ValueError("negative units")

    if units > MAX_UNITS:
        raise ValueError("Units exceed allowed range")

    if not net_sales.is_finite():
        raise ValueError("Invalid net sales")

    if net_sales < 0:
        raise ValueError("Negative net sales")

    if net_sales > MAX_SALES:
        raise ValueError("Net sales exceed allowed range")

    if net_sales != net_sales.quantize(Decimal("0.01")):
        raise ValueError(
            "Net sales must have at most two decimal places"
        )

    if db.session.get(SKU, sku_id) is None:
        raise ValueError("Unknown SKU")

    if db.session.get(Store, store_id) is None:
        raise ValueError("Unknown store")

    return sku_id, store_id, sale_date, units, net_sales


def rebuild_week(sku_id, store_id, week_start):
    week_end = week_start + timedelta(days=6)

    units, revenue = db.session.query(
        func.sum(SalesDaily.units),
        func.sum(SalesDaily.net_sales)
    ).filter(
        SalesDaily.sku_id == sku_id,
        SalesDaily.store_id == store_id,
        SalesDaily.sale_date.between(week_start, week_end)
    ).one()

    units = units or 0
    revenue = revenue or Decimal("0.00")

    if units > MAX_UNITS:
        raise ValueError("Weekly units exceed allowed range")

    if revenue > MAX_SALES:
        raise ValueError("Weekly net sales exceed allowed range")

    periods = db.session.query(
        Promotion.start_date, Promotion.end_date
    ).filter(
        Promotion.sku_id == sku_id,
        Promotion.store_id == store_id,
        Promotion.start_date <= week_end,
        Promotion.end_date >= week_start
    ).all()
    promo_flag = bool(promotion_flag(week_start, periods))

    holiday_flag = Holiday.query.filter(
        Holiday.holiday_date.between(week_start, week_end)
    ).first() is not None

    weekly = db.session.get(
        SalesWeekly,
        (sku_id, store_id, week_start)
    )

    if weekly is None:
        weekly = SalesWeekly(
            sku_id=sku_id,
            store_id=store_id,
            week_start=week_start
        )
        db.session.add(weekly)

    weekly.units = units
    weekly.net_sales = revenue
    weekly.promo_flag = promo_flag
    weekly.holiday_flag = holiday_flag


def import_sales_csv(file):
    try:
        content = file.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("CSV must use UTF-8 encoding")

    reader = csv.DictReader(StringIO(content))

    if reader.fieldnames != EXPECTED_HEADER:
        raise ValueError(
            "Invalid CSV header. Expected: "
            + ", ".join(EXPECTED_HEADER)
        )

    rows_loaded = 0
    rows_rejected = 0
    reasons = []
    seen = set()

    try:
        for row_number, row in enumerate(reader, start=2):
            try:
                with db.session.begin_nested():
                    sku, store, day, units, revenue = (
                        validate_row(row)
                    )

                    key = (sku, store, day)

                    if key in seen:
                        raise ValueError(
                            "Duplicate daily sales record in CSV"
                        )

                    monday = day - timedelta(
                        days=day.weekday()
                    )

                    daily = db.session.get(SalesDaily, key)

                    if daily is None:
                        daily = SalesDaily(
                            sku_id=sku,
                            store_id=store,
                            sale_date=day
                        )
                        db.session.add(daily)

                    daily.units = units
                    daily.net_sales = revenue

                    db.session.flush()

                    rebuild_week(sku, store, monday)

                    db.session.flush()

                seen.add(key)
                rows_loaded += 1

            except ValueError as error:
                rows_rejected += 1
                reasons.append(
                    f"Row {row_number}: {error}"
                )

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return {
        "rows_loaded": rows_loaded,
        "rows_rejected": rows_rejected,
        "reasons": reasons
    }