#F-01 Sales importer : validate daily rows and aggregate to weeks.
import argparse
import csv
import logging
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from app.domain.validators import clean_text
from app.utils.decorators import timed

REQUIRED_COLUMNS = ("sku_id", "store_id", "sale_date", "units", "net_sales")

class InvalidHeaderError(ValueError):
    #The file header is missing required columns (the API returns 400).
    pass

@dataclass
class ImportResult:
    rows_loaded: int = 0
    rows_rejected: int = 0
    reasons: list = field(default_factory=list)
    # (sku_id, store_id, week_start) -> [units, net_sales]
    weekly: dict = field(default_factory=dict)
    # (sku_id, store_id, sale_date) -> units
    daily: dict = field(default_factory=dict)

    def as_response(self) -> dict:
        """The shape the API will return: {rows_loaded, rows_rejected, reasons}."""
        return {
            "rows_loaded": self.rows_loaded,
            "rows_rejected": self.rows_rejected,
            "reasons": self.reasons,
        }

def week_start_of(day: date) -> date:
    """Monday of the ISO week that contains day."""
    return day - timedelta(days=day.weekday())

def _parse_row(row: dict, returns_feed: bool):
    """Return (sku_id, store_id, sale_date, units, net_sales) or raise ValueError(reason)."""
    try:
        sku_id = clean_text(row.get("sku_id") or "", "sku_id")
    except ValueError:
        raise ValueError("missing sku_id") from None
    try:
        store_id = clean_text(row.get("store_id") or "", "store_id")
    except ValueError:
        raise ValueError("missing store_id") from None
    try:
        sale_date = date.fromisoformat((row.get("sale_date") or "").strip())
    except ValueError:
        raise ValueError("invalid sale_date") from None
    try:
        units = int((row.get("units") or "").strip())
    except ValueError:
        raise ValueError("invalid units") from None
    if units < 0 and not returns_feed:
        raise ValueError("negative units")  # R-05
    try:
        net_sales = Decimal((row.get("net_sales") or "").strip())
        if not net_sales.is_finite():
            raise InvalidOperation
    except InvalidOperation:
        raise ValueError("invalid net_sales") from None
    return sku_id, store_id, sale_date, units, net_sales.quantize(Decimal("0.01"))

def _process(file_obj, returns_feed: bool) -> ImportResult:
    reader = csv.DictReader(file_obj)
    header = [h.strip() for h in (reader.fieldnames or [])]
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        raise InvalidHeaderError(f"missing columns: {', '.join(missing)}")
    reader.fieldnames = header

    result = ImportResult()
    for row in reader:
        try:
            sku_id, store_id, sale_date, units, net_sales = _parse_row(row, returns_feed)
        except ValueError as exc:
            result.rows_rejected += 1
            result.reasons.append(f"row {reader.line_num}: {exc}")
            continue
        key = (sku_id, store_id, week_start_of(sale_date))
        totals = result.weekly.setdefault(key, [0, Decimal("0.00")])
        totals[0] += units
        totals[1] += net_sales
        day_key = (sku_id, store_id, sale_date)
        result.daily[day_key] = result.daily.get(day_key, 0) + units
        result.rows_loaded += 1
    return result

@timed
def import_sales(source, returns_feed: bool = False) -> ImportResult:
    #Import a sales CSV. source is a file path or an open text file.

    #Rows with units below zero are rejected unless returns_feed is True (R-05).
    #A wrong header raises InvalidHeaderError.

    if hasattr(source, "read"):
        return _process(source, returns_feed)
    with open(source, newline="", encoding="utf-8-sig") as f:
        return _process(f, returns_feed)

def main() -> None:
    parser = argparse.ArgumentParser(description="Import a daily sales CSV (F-01).")
    parser.add_argument("path", help="CSV with sku_id,store_id,sale_date,units,net_sales")
    parser.add_argument("--returns", action="store_true", help="file is the returns feed")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    result = import_sales(args.path, returns_feed=args.returns)
    print(result.as_response())
    for (sku, store, week), (units, sales) in sorted(result.weekly.items()):
        print(f"{sku} {store} {week} units={units} net_sales={sales}")

if __name__ == "__main__":
    main()