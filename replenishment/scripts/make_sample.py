"""Generate sample data (TDD section 20): 3 categories, 10 SKUs, 3 stores, 60 weeks, seed 42.

Run from the replenishment folder:  python -m scripts.make_sample
Writes to data/sample/: sales_sample.csv, returns_sample.csv, sku_master.csv,
promotions_sample.csv, holidays_sample.csv
"""

import csv
import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np

SEED = 42
OUT = Path(__file__).resolve().parents[1] / "data" / "sample"
LAST_WEEK = date(2026, 11, 30)          # Monday of the final week
N_WEEKS = 60
STORES = ["ST01", "ST02", "ST03"]
# sku_id, category, case_pack, moq, lead_time_days, unit_cost
SKUS = [
    ("SKU001", "Beverages", 6, 12, 5, 45.00),
    ("SKU002", "Beverages", 12, 24, 7, 30.00),
    ("SKU003", "Beverages", 6, 0, 4, 60.00),
    ("SKU004", "Snacks", 10, 20, 6, 20.00),
    ("SKU005", "Snacks", 12, 12, 5, 25.00),
    ("SKU006", "Snacks", 6, 0, 8, 35.00),
    ("SKU007", "Dairy", 4, 8, 3, 55.00),
    ("SKU008", "Dairy", 6, 12, 3, 40.00),
    ("SKU009", "Beverages", 6, 12, 5, 50.00),   # new product: 5 weeks only (F-09)
    ("SKU010", "Snacks", 10, 10, 6, 28.00),     # new product: 5 weeks only (F-09)
]
NEW_SKUS = {"SKU009", "SKU010"}
NEW_SKU_WEEKS = 5
RETURNS_SKU = "SKU003"                   # appears with negative units in the returns file (R-05)
HOLIDAYS = [date(2025, 10, 20), date(2025, 12, 25), date(2026, 1, 26), date(2026, 3, 4),
            date(2026, 8, 15), date(2026, 10, 2), date(2026, 11, 8)]
DAY_WEIGHTS = [0.12, 0.12, 0.12, 0.13, 0.15, 0.18, 0.18]   # Mon..Sun share of weekly units
PHASE = {"Beverages": 0.0, "Snacks": 1.5, "Dairy": 3.0}


def main() -> None:
    rng = np.random.default_rng(SEED)
    OUT.mkdir(parents=True, exist_ok=True)
    first_week = LAST_WEEK - timedelta(weeks=N_WEEKS - 1)
    weeks = [first_week + timedelta(weeks=i) for i in range(N_WEEKS)]
    holiday_weeks = {h - timedelta(days=h.weekday()) for h in HOLIDAYS}

    # promotion calendar: ~8 promo weeks per SKU, 5 days starting Mon-Wed, all stores
    promotions, promo_weeks = [], {}
    for sku_id, *_ in SKUS:
        pool = weeks[-NEW_SKU_WEEKS:] if sku_id in NEW_SKUS else weeks
        picks = rng.choice(len(pool), size=min(8, len(pool) // 2), replace=False)
        promo_weeks[sku_id] = set()
        for i in sorted(picks):
            start = pool[i] + timedelta(days=int(rng.integers(0, 3)))
            promotions.append((sku_id, "", start, start + timedelta(days=4)))
            promo_weeks[sku_id].add(pool[i])

    sales_rows = []
    for sku_id, category, _cp, _moq, _lt, unit_cost in SKUS:
        sku_weeks = weeks[-NEW_SKU_WEEKS:] if sku_id in NEW_SKUS else weeks
        for store in STORES:
            base = rng.uniform(30, 120)
            for week in sku_weeks:
                i = weeks.index(week)
                woy = week.isocalendar()[1]
                season = 1 + 0.30 * math.sin(2 * math.pi * woy / 52 + PHASE[category])
                promo = 1.6 if week in promo_weeks[sku_id] else 1.0
                holiday = 1.25 if week in holiday_weeks else 1.0
                trend = 1 + 0.002 * i
                noise = 1 + rng.normal(0, 0.08)
                units = max(0, int(round(base * season * promo * holiday * trend * noise)))
                if units == 0:
                    continue
                daily = rng.multinomial(units, DAY_WEIGHTS)
                price = unit_cost * 1.3 * (0.85 if promo > 1 else 1.0)
                for d, u in enumerate(daily):
                    if u:
                        sales_rows.append((sku_id, store, week + timedelta(days=d), int(u),
                                           f"{u * price:.2f}"))

    with open(OUT / "sales_sample.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sku_id", "store_id", "sale_date", "units", "net_sales"])
        w.writerows(sales_rows)
    with open(OUT / "returns_sample.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sku_id", "store_id", "sale_date", "units", "net_sales"])
        w.writerow([RETURNS_SKU, "ST01", LAST_WEEK - timedelta(days=9), -2, "-117.00"])
        w.writerow([RETURNS_SKU, "ST01", LAST_WEEK - timedelta(days=3), -1, "-58.50"])
        w.writerow([RETURNS_SKU, "ST02", LAST_WEEK - timedelta(days=16), -3, "-175.50"])
    with open(OUT / "sku_master.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sku_id", "category", "case_pack", "moq", "lead_time_days", "unit_cost"])
        w.writerows([(s, c, cp, m, lt, f"{uc:.2f}") for s, c, cp, m, lt, uc in SKUS])
    with open(OUT / "promotions_sample.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sku_id", "store_id", "start", "end"])
        w.writerows(promotions)
    with open(OUT / "holidays_sample.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["holiday_date"])
        w.writerows([(h,) for h in HOLIDAYS])
    print(f"sales rows: {len(sales_rows)}, promotions: {len(promotions)}, files in {OUT}")

if __name__ == "__main__":
    main()