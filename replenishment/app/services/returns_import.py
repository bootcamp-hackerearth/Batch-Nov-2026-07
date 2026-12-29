"""R-05: the returns feed, the only place negative units are accepted."""
import csv
from datetime import date
from decimal import Decimal, InvalidOperation

from app.db.models import SalesReturn, Sku, Store
from app.extensions import database
from app.services.sales_import import EXPECTED_HEADERS


def import_returns(file) -> dict:
    reader = csv.DictReader(file)
    if reader.fieldnames != EXPECTED_HEADERS:
        raise ValueError("Invalid CSV header")

    totals, reasons, loaded = {}, [], 0
    for number, row in enumerate(reader, start=2):
        try:
            key = (row["sku_id"], row["store_id"], date.fromisoformat(row["sale_date"]))
            units, amount = int(row["units"]), Decimal(row["net_sales"])
            if database.session.get(Sku, key[0]) is None:
                raise ValueError(f"Unknown sku_id '{key[0]}'")
            if database.session.get(Store, key[1]) is None:
                raise ValueError(f"Unknown store_id '{key[1]}'")
            if units >= 0 or not amount.is_finite():
                raise ValueError("A return needs negative units and a valid net_sales")
            old_units, old_amount = totals.get(key, (0, Decimal("0")))
            totals[key] = (old_units + units, old_amount + amount)
            loaded += 1
        except (ValueError, InvalidOperation, TypeError) as exc:
            reasons.append(f"Row {number}: {exc}")

    # same rule as sales: re-importing a day replaces it
    for (sku_id, store_id, day), (units, amount) in totals.items():
        database.session.merge(SalesReturn(sku_id=sku_id, store_id=store_id,
                                           return_date=day, units=units, net_sales=amount))
    database.session.commit()
    return {"rows_loaded": loaded, "rows_rejected": len(reasons), "reasons": reasons}
