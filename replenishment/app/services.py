import csv
import io
from collections import defaultdict
from datetime import datetime
from decimal import Decimal

from app.extensions import db
from app.models import SalesWeekly, SKU, Store


def process_sales_csv(file_content):
    reader = csv.DictReader(io.StringIO(file_content))

    required_columns = {
        "sku_id",
        "store_id",
        "sale_date",
        "units",
        "net_sales"
    }

    if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
        raise ValueError("Invalid CSV columns")

    weekly_sales = defaultdict(
        lambda: {"units": 0, "net_sales": Decimal("0.00")}
    )

    rejected_rows = []

    for row_number, row in enumerate(reader, start=2):
        try:
            units = int(row["units"])

            if units < 0:
                rejected_rows.append({
                    "row": row_number,
                    "reason": "negative units"
                })
                continue

            sale_date = datetime.strptime(
                row["sale_date"], "%Y-%m-%d"
            ).date()

            week_start = sale_date.fromordinal(
                sale_date.toordinal() - sale_date.weekday()
            )

            key = (row["sku_id"], row["store_id"], week_start)

            weekly_sales[key]["units"] += units
            weekly_sales[key]["net_sales"] += Decimal(row["net_sales"])

        except (ValueError, TypeError):
            rejected_rows.append({
                "row": row_number,
                "reason": "invalid row data"
            })

    rows_loaded = 0

    for (sku_id, store_id, week_start), values in weekly_sales.items():
        sku = db.session.get(SKU, sku_id)
        store = db.session.get(Store, store_id)

        if not sku or not store:
            rejected_rows.append({
                "sku_id": sku_id,
                "store_id": store_id,
                "reason": "SKU or Store not found"
            })
            continue

        sales = db.session.get(
            SalesWeekly,
            (sku_id, store_id, week_start)
        )

        if sales:
            sales.units += values["units"]
            sales.net_sales += values["net_sales"]
        else:
            sales = SalesWeekly(
                sku_id=sku_id,
                store_id=store_id,
                week_start=week_start,
                units=values["units"],
                net_sales=values["net_sales"],
                promo_flag=False,
                holiday_flag=False
            )
            db.session.add(sales)

        rows_loaded += 1

    db.session.commit()

    return rows_loaded, rejected_rows
    