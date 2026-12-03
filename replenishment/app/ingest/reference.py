#Loaders for reference data: SKU master, promotion calendar, holidays
import csv
from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional, Set, Tuple
from app.domain.sku import SKU
from app.features.features import Promotion


def load_skus(path) -> List[SKU]:
    #Read sku_master.csv into validated SKU objects
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [
            SKU(row["sku_id"], row["category"], int(row["case_pack"]), int(row["moq"]),
                int(row["lead_time_days"]), Decimal(row["unit_cost"]))
            for row in csv.DictReader(f)
        ]


def load_promotions(path) -> List[Promotion]:
    #Read promotions_sample.csv. A blank sku_id or store_id means 'all'
    def blank_to_none(value: str) -> Optional[str]:
        value = (value or "").strip()
        return value or None

    with open(path, newline="", encoding="utf-8-sig") as f:
        return [
            Promotion(date.fromisoformat(row["start"]), date.fromisoformat(row["end"]),
                      sku_id=blank_to_none(row["sku_id"]), store_id=blank_to_none(row["store_id"]))
            for row in csv.DictReader(f)
        ]


def load_holidays(path) -> Set[date]:
    #Read holidays_sample.csv (one column: holiday_date)
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {date.fromisoformat(row["holiday_date"]) for row in csv.DictReader(f)}



def load_inventory(path) -> Dict[Tuple[str, str], Tuple[int, int]]:
    """Read inventory_sample.csv: (sku_id, store_id) -> (on_hand, on_order)."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {
            (row["sku_id"].strip(), row["store_id"].strip()):
                (int(row["on_hand"]), int(row["on_order"]))
            for row in csv.DictReader(f)
        }