import csv
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from io import StringIO

from app.extensions import db
from app.db_models import SKU, Store, SalesWeekly


EXPECTED_HEADER = [
    "sku_id",
    "store_id",
    "sale_date",
    "units",
    "net_sales"
]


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

    weekly_sales = {}

    for row_number, row in enumerate(reader, start=2):
        try:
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

            if units > 2147483647:
                raise ValueError("Units exceed allowed range")

            if not net_sales.is_finite():
                raise ValueError("Invalid net sales")

            if net_sales < 0:
                raise ValueError("Negative net sales")

            if net_sales > Decimal("9999999999.99"):
                raise ValueError("Net sales exceed allowed range")

            if net_sales != net_sales.quantize(
                Decimal("0.01")
            ):
                raise ValueError(
                    "Net sales must have at most two decimal places"
                )

            if db.session.get(SKU, sku_id) is None:
                raise ValueError("Unknown SKU")

            if db.session.get(Store, store_id) is None:
                raise ValueError("Unknown store")

            week_start = sale_date - timedelta(
                days=sale_date.weekday()
            )

            key = (sku_id, store_id, week_start)

            if key not in weekly_sales:
                weekly_sales[key] = {
                    "units": 0,
                    "net_sales": Decimal("0.00")
                }

            new_units = (
                weekly_sales[key]["units"] + units
            )

            new_net_sales = (
                weekly_sales[key]["net_sales"] + net_sales
            )

            if new_units > 2147483647:
                raise ValueError("Weekly units exceed allowed range")

            if new_net_sales > Decimal("9999999999.99"):
                raise ValueError(
                    "Weekly net sales exceed allowed range"
                )

            weekly_sales[key]["units"] = new_units
            weekly_sales[key]["net_sales"] = new_net_sales

            rows_loaded += 1

        except ValueError as error:
            rows_rejected += 1

            reasons.append(
                f"Row {row_number}: {error}"
            )

    try:
        for key, values in weekly_sales.items():
            sku_id, store_id, week_start = key

            sale = db.session.get(
                SalesWeekly,
                (sku_id, store_id, week_start)
            )

            if sale is None:
                sale = SalesWeekly(
                    sku_id=sku_id,
                    store_id=store_id,
                    week_start=week_start,
                    units=values["units"],
                    net_sales=values["net_sales"],
                    promo_flag=False,
                    holiday_flag=False
                )

                db.session.add(sale)

            else:
                sale.units = values["units"]
                sale.net_sales = values["net_sales"]

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return {
        "rows_loaded": rows_loaded,
        "rows_rejected": rows_rejected,
        "reasons": reasons
    }
