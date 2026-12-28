import csv
from io import StringIO
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from flask import current_app
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import SalesDaily, SalesWeekly, SKU, Store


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

    daily_sales = {}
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
            # Validate the number of columns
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

            week_start = sale_date - timedelta(
                days=sale_date.weekday()
            )

            units = int(row["units"].strip())
            net_sales = Decimal(row["net_sales"].strip())

            if units < 0:
                raise ValueError("negative units")

            if not net_sales.is_finite():
                raise ValueError(
                    "net_sales must be a finite number"
                )

            if net_sales < 0:
                raise ValueError("negative net_sales")

            if units > MAX_UNITS:
                raise ValueError("units exceed allowed limit")

            if net_sales > MAX_NET_SALES:
                raise ValueError(
                    "net_sales exceeds allowed limit"
                )

            net_sales = net_sales.quantize(
                Decimal("0.01")
            )

            daily_key = (sku_id, store_id, sale_date)
            weekly_key = (sku_id, store_id, week_start)

            existing_daily = daily_sales.get(
                daily_key,
                {
                    "units": 0,
                    "net_sales": Decimal("0.00")
                }
            )

            existing_weekly = weekly_sales.get(
                weekly_key,
                {
                    "units": 0,
                    "net_sales": Decimal("0.00")
                }
            )

            daily_units = existing_daily["units"] + units
            daily_net_sales = (
                existing_daily["net_sales"] + net_sales
            )

            weekly_units = existing_weekly["units"] + units
            weekly_net_sales = (
                existing_weekly["net_sales"] + net_sales
            )

            # Validate daily totals
            if daily_units > MAX_UNITS:
                raise ValueError(
                    "daily units exceed allowed limit"
                )

            if daily_net_sales > MAX_NET_SALES:
                raise ValueError(
                    "daily net_sales exceeds allowed limit"
                )

            # Validate weekly totals
            if weekly_units > MAX_UNITS:
                raise ValueError(
                    "weekly units exceed allowed limit"
                )

            if weekly_net_sales > MAX_NET_SALES:
                raise ValueError(
                    "weekly net_sales exceeds allowed limit"
                )

            daily_sales[daily_key] = {
                "units": daily_units,
                "net_sales": daily_net_sales
            }

            weekly_sales[weekly_key] = {
                "units": weekly_units,
                "net_sales": weekly_net_sales
            }

            rows_loaded += 1

        except (
            ValueError,
            TypeError,
            InvalidOperation
        ) as error:

            rows_rejected += 1
            reasons.append(f"Row {row_number}: {error}")

    # A daily snapshot must not be partially applied when rows are invalid.
    if rows_rejected and rows_loaded:
        return {
            "error": "Mixed valid and invalid rows; no sales saved",
            "rows_loaded": 0,
            "rows_rejected": len(rows),
            "reasons": reasons
        }, 400

    try:
        for sku_id, store_id, week_start in sorted(weekly_sales):
            week_end = week_start + timedelta(days=7)
            key = (sku_id, store_id, week_start)
            weekly = db.session.get(SalesWeekly, key)
            existing = SalesDaily.query.filter(
                SalesDaily.sku_id == sku_id,
                SalesDaily.store_id == store_id,
                SalesDaily.sale_date >= week_start,
                SalesDaily.sale_date < week_end
            ).all()
            totals = {
                r.sale_date: (r.units, r.net_sales) for r in existing
            }
            incoming = {
                day: (v["units"], v["net_sales"])
                for (sku, store, day), v in daily_sales.items()
                if sku == sku_id and store == store_id
                and week_start <= day < week_end
            }
            # Legacy weekly totals cannot safely be split into days.
            if weekly is not None and (
                not existing
                or weekly.units != sum(v[0] for v in totals.values())
                or weekly.net_sales != sum(v[1] for v in totals.values())
            ) and len(incoming) != 7:
                raise ValueError(
                    f"Full seven-day snapshot required for {sku_id}, "
                    f"{store_id}, week {week_start}"
                )
            totals.update(incoming)
            units = sum(v[0] for v in totals.values())
            net_sales = sum(v[1] for v in totals.values())
            if units > MAX_UNITS or net_sales > MAX_NET_SALES:
                raise ValueError("Combined weekly totals exceed allowed limit")

            for day, (day_units, day_sales) in incoming.items():
                db.session.merge(SalesDaily(
                    sku_id=sku_id, store_id=store_id, sale_date=day,
                    units=day_units, net_sales=day_sales
                ))

            if weekly is None:
                db.session.add(SalesWeekly(
                    sku_id=sku_id, store_id=store_id, week_start=week_start,
                    units=units, net_sales=net_sales,
                    promo_flag=False, holiday_flag=False
                ))
            else:
                weekly.units = units
                weekly.net_sales = net_sales

        db.session.commit()

    except ValueError as error:
        db.session.rollback()
        return {"error": str(error), "rows_loaded": 0}, 409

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