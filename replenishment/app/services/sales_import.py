import csv
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from typing import TextIO

from sqlalchemy import select

from app.db.models import Holiday, Promotion, SalesDaily, SalesWeekly, Sku, Store
from app.features.features import holiday_flag, promo_flag
from app.extensions import database


EXPECTED_HEADERS = [
    "sku_id",
    "store_id",
    "sale_date",
    "units",
    "net_sales",
]


def import_sales(file: TextIO) -> dict:
    """Import daily sales and aggregate them into weekly records."""

    reader = csv.DictReader(file)

    if reader.fieldnames != EXPECTED_HEADERS:
        raise ValueError("Invalid CSV header")

    daily_sales = defaultdict(
        lambda: {"units": 0, "net_sales": Decimal("0.00")}
    )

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

            if not sku_id or database.session.get(Sku, sku_id) is None:
                raise ValueError(f"Unknown sku_id '{sku_id}'")
            if not store_id or database.session.get(Store, store_id) is None:
                raise ValueError(f"Unknown store_id '{store_id}'")

            if units < 0:
                raise ValueError("Negative units are not allowed")

            if not net_sales.is_finite() or not 0 <= net_sales < 10**9:
                raise ValueError("Invalid net_sales value")

            if units > 1_000_000:
                raise ValueError("units is implausibly large")

            # one mistyped year would otherwise make every product look discontinued
            if sale_date > date.today():
                raise ValueError("sale_date is in the future")

            week_start = sale_date - timedelta(days=sale_date.weekday())

            daily_key = (sku_id, store_id, sale_date)
            weekly_key = (sku_id, store_id, week_start)

            daily_sales[daily_key]["units"] += units
            daily_sales[daily_key]["net_sales"] += net_sales

            weekly_sales[weekly_key]["units"] += units
            weekly_sales[weekly_key]["net_sales"] += net_sales

            rows_loaded += 1

        except (ValueError, InvalidOperation, TypeError) as exc:
            rows_rejected += 1
            reasons.append(f"Row {row_number}: {exc}")

    try:
        holidays = database.session.execute(select(Holiday.holiday_date)).scalars().all()
        promotions = defaultdict(list)
        for promo in database.session.execute(select(Promotion)).scalars():
            promotions[promo.sku_id].append((promo.start_date, promo.end_date))

        for (sku_id, store_id, sale_date), values in daily_sales.items():

            existing = database.session.execute(
                select(SalesDaily).where(
                    SalesDaily.sku_id == sku_id,
                    SalesDaily.store_id == store_id,
                    SalesDaily.sale_date == sale_date,
                )
            ).scalar_one_or_none()

            if existing:
                # Re-importing a day replaces it, so totals never double
                existing.units = values["units"]
                existing.net_sales = values["net_sales"]
            else:
                record = SalesDaily(
                    sku_id=sku_id,
                    store_id=store_id,
                    sale_date=sale_date,
                    units=values["units"],
                    net_sales=values["net_sales"],
                )
                database.session.add(record)

        for (sku_id, store_id, week_start), values in weekly_sales.items():

            # Rebuild the week from all stored days
            days = database.session.execute(
                select(SalesDaily).where(
                    SalesDaily.sku_id == sku_id,
                    SalesDaily.store_id == store_id,
                    SalesDaily.sale_date >= week_start,
                    SalesDaily.sale_date < week_start + timedelta(days=7),
                )
            ).scalars().all()
            values = {
                "units": sum(d.units for d in days),
                "net_sales": sum(d.net_sales for d in days),
            }

            existing = database.session.execute(
                select(SalesWeekly).where(
                    SalesWeekly.sku_id == sku_id,
                    SalesWeekly.store_id == store_id,
                    SalesWeekly.week_start == week_start,
                )
            ).scalar_one_or_none()

            flags = {
                "promo_flag": bool(promo_flag(week_start, promotions[sku_id])),
                "holiday_flag": bool(holiday_flag(week_start, holidays)),
            }
            if existing:
                existing.units = values["units"]
                existing.net_sales = values["net_sales"]
                existing.promo_flag = flags["promo_flag"]
                existing.holiday_flag = flags["holiday_flag"]
            else:
                record = SalesWeekly(
                    sku_id=sku_id,
                    store_id=store_id,
                    week_start=week_start,
                    units=values["units"],
                    net_sales=values["net_sales"],
                    **flags,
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