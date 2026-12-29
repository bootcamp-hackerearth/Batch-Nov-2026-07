"""Loads master data, calendar and sales. Run: python -m scripts.load_sample"""
import csv
import random
from datetime import date

from app import create_app
from app.db.models import Holiday, Inventory, Promotion, Sku, Store
from app.extensions import database
from app.services.sales_import import import_sales
from scripts.make_sample import OUT, SKUS, STORES


def read(name):
    with open(OUT / name, newline="") as f:
        return list(csv.DictReader(f))


with create_app().app_context():
    for sku, category in SKUS:
        database.session.merge(Sku(sku_id=sku, category=category, case_pack=6, moq=12,
                                   lead_time_days=5, unit_cost=40 * int(sku[3:])))
    for store, fmt in STORES:
        database.session.merge(Store(store_id=store, format=fmt, region="South"))
    database.session.flush()
    stock = random.Random(42)
    for sku, _ in SKUS:
        for store, _ in STORES:
            database.session.merge(Inventory(sku_id=sku, store_id=store,
                                             on_hand=stock.randint(0, 100), on_order=0))
    database.session.query(Promotion).delete()
    for row in read("promotions.csv"):
        database.session.add(Promotion(sku_id=row["sku_id"],
                                       start_date=date.fromisoformat(row["start_date"]),
                                       end_date=date.fromisoformat(row["end_date"])))
    for row in read("holidays.csv"):
        database.session.merge(Holiday(holiday_date=date.fromisoformat(row["holiday_date"]),
                                       name=row["name"]))
    database.session.commit()
    with open(OUT / "sales_sample.csv", newline="") as f:
        result = import_sales(f)
    print(result["rows_loaded"], "loaded,", result["rows_rejected"], "rejected")
