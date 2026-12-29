"""Writes the sample CSVs (seed 42). Run: python -m scripts.make_sample [--weeks 60]"""
import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

OUT = Path("data/sample")
END = date(2026, 12, 27)  # a Sunday, so the last week is complete
SKUS = [(f"SKU{i:03d}", ["Food", "Beverages", "Home"][i % 3]) for i in range(1, 11)]
STORES = [("STORE001", "flagship"), ("STORE002", "standard"), ("STORE003", "express")]
NEW_SKUS = {"SKU009", "SKU010"}  # only 5 weeks of history (F-09)


def write(name, header, rows):
    with open(OUT / name, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def main(weeks=60):
    random.seed(42)
    start = END - timedelta(days=weeks * 7 - 1)
    promos = [(sku, start + timedelta(weeks=w), start + timedelta(weeks=w, days=6))
              for sku, _ in SKUS for w in random.sample(range(weeks), 5)]
    sales = []
    for sku, _ in SKUS:
        for store, _ in STORES:
            base = random.randint(3, 20)
            first = END - timedelta(days=34) if sku in NEW_SKUS else start
            day = first
            while day <= END:
                lift = 1.5 if any(s == sku and a <= day <= b for s, a, b in promos) else 1
                lift *= 1.3 if day.month in (10, 11, 12) else 1
                units = max(0, round(base * lift + random.gauss(0, base * 0.2)))
                sales.append((sku, store, day, units, units * 100))
                day += timedelta(days=1)
    header = ["sku_id", "store_id", "sale_date", "units", "net_sales"]
    write("sales_sample.csv", header, sales)
    # upcoming promotions, added after the sales so history is unchanged
    promos += [(sku, END + timedelta(days=8), END + timedelta(days=14)) for sku, _ in SKUS]
    write("returns_sample.csv", header, [("SKU001", "STORE001", END, -2, -200)])
    write("promotions.csv", ["sku_id", "start_date", "end_date"], promos)
    write("holidays.csv", ["holiday_date", "name"], [
        (date(y, m, d), n) for y in (2025, 2026, 2027) for m, d, n in (
            (1, 26, "Republic Day"), (8, 15, "Independence Day"), (10, 2, "Gandhi Jayanti"))])
    print(f"Wrote {len(sales)} sales rows to {OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weeks", type=int, default=60)
    main(parser.parse_args().weeks)
