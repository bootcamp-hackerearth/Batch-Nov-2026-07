import csv
from datetime import date
from decimal import Decimal, InvalidOperation

from app.extensions import db
from app.db_models.sales_weekly import SalesWeekly

REQUIRED_HEADERS = {
    "sku_id", "store_id", "week_start", "units", "net_sales",
    "promo_flag", "holiday_flag",
}


def parse_bool(value):
    normalized = str(value).strip().lower()
    if normalized in {"1", "true", "yes", "y"}:
        return True
    if normalized in {"0", "false", "no", "n"}:
        return False
    raise ValueError("Boolean fields must be true/false or 1/0")


def import_sales_csv(file_stream):
    text_stream = (line.decode("utf-8-sig") for line in file_stream)
    reader = csv.DictReader(text_stream)
    if not reader.fieldnames or not REQUIRED_HEADERS.issubset(set(reader.fieldnames)):
        raise ValueError("CSV header is invalid")

    imported = 0
    for row in reader:
        try:
            units = int(row["units"])
            net_sales = Decimal(row["net_sales"])
            if units < 0 or net_sales < 0:
                raise ValueError("units and net_sales cannot be negative")
            record = SalesWeekly(
                sku_id=row["sku_id"].strip(),
                store_id=row["store_id"].strip(),
                week_start=date.fromisoformat(row["week_start"].strip()),
                units=units,
                net_sales=net_sales,
                promo_flag=parse_bool(row["promo_flag"]),
                holiday_flag=parse_bool(row["holiday_flag"]),
            )
            db.session.merge(record)
            imported += 1
        except (ValueError, InvalidOperation, KeyError) as exc:
            db.session.rollback()
            raise ValueError(f"Invalid CSV row: {exc}") from exc

    db.session.commit()
    return imported
