"""Quick Day 12 checks: F-08 drivers (value objects) and F-09 new products (plain asserts).

Needs the sample data:  python -m scripts.make_sample
"""
import uuid
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from app.approval.workflow import ApprovalWorkflow, InMemoryRecommendationStore
from app.domain.forecast import Forecast
from app.ingest.importer import import_sales
from app.ingest.reference import load_holidays, load_inventory, load_promotions, load_skus
from app.models.new_product import (
    CATEGORY_AVERAGE_MODEL, category_averages, forecast_new_products, provisional_series,
)
from app.models.runner import run_forecast_all, to_forecast_rows
from app.replenish.planner import ReplenishmentPlanner, forecast_totals
from app.replenish.rules import Driver, explain_drivers

# --- Driver is a value object ---
a, b = Driver(0, 412, "Forecast"), Driver(0, 412, "Forecast")
assert a == b and hash(a) == hash(b) and len({a, b}) == 1
assert str(a) == "Forecast" and "Driver(" in repr(a)
small = Driver(1, 15, "Safety")
assert small < a and not a < small and sorted([a, small]) == [small, a]
assert Driver(1, 10, "later") < Driver(0, 10, "earlier")     # tie: earlier position wins
try:
    a < 5
    raise SystemExit("comparison with a number should fail")
except TypeError:
    pass
print("Driver dunder methods OK")

# --- F-08: the BRD example, word for word ---
assert explain_drivers(412, 14.76, 5, 20, 10, 402, 12, 6) == [
    "Forecast next 8 weeks: 412 units",
    "Safety stock for 5-day lead time: 15 units",
    "On hand and on order: 30 units",
]
print("F-08 BRD example OK")

# no stock position -> the pack-rounding line takes its place; MOQ line; provisional; singular
assert explain_drivers(100, 10, 4, 0, 0, 114, 0, 6) == [
    "Forecast next 8 weeks: 100 units",
    "Safety stock for 4-day lead time: 10 units",
    "Rounded up to case pack of 6: +4 units",
]
assert explain_drivers(2, 1, 3, 0, 0, 12, 12, 6) == [
    "Forecast next 8 weeks: 2 units",
    "Safety stock for 3-day lead time: 1 unit",
    "Minimum order quantity applies: 12 units",
]
assert explain_drivers(412, 14.76, 5, 20, 10, 402, 12, 6, provisional=True)[0] == \
    "Forecast next 8 weeks: 412 units (provisional, new product)"
for args in [(412, 14.76, 5, 20, 10, 402, 12, 6), (100, 10, 4, 0, 0, 114, 0, 6),
             (2, 1, 3, 0, 0, 12, 12, 6), (50, 0, 1, 10, 0, 42, 0, 6)]:
    assert len(explain_drivers(*args)) == 3                      # always exactly three
print("F-08 other cases OK")

# --- F-09 by hand: category average x 0.8, new products excluded from the average ---
last = date(2026, 11, 30)


def series(sku, n_weeks, units, store="ST1"):
    return {(sku, store, last - timedelta(weeks=k)): units for k in range(n_weeks)}


data = {}
data.update(series("Z", 8, 10))      # established (exactly 8 weeks)
data.update(series("Y", 8, 30))      # established
data.update(series("X", 7, 999))     # 7 weeks: new product
cats = {"Z": "Cat", "Y": "Cat", "X": "Cat"}
assert category_averages(data, cats) == {"Cat": (8 * 10 + 8 * 30) / 16}      # 20.0, X not used
fc = forecast_new_products(data, cats)
assert {(s, st) for (s, st, _w) in fc} == {("X", "ST1")}
assert len(fc) == 8 and {v for v in fc.values()} == {(16.0, CATEGORY_AVERAGE_MODEL)}   # 20 x 0.8
assert min(w for (_s, _st, w) in fc) == last + timedelta(weeks=1)
assert max(w for (_s, _st, w) in fc) == last + timedelta(weeks=8)
assert provisional_series(fc) == {("X", "ST1")}
print("F-09 hand calculation OK: 20.0 x 0.8 = 16.0")

# a category without any established SKU-store has no average -> no forecast
orphan = series("N", 3, 50)
assert forecast_new_products(orphan, {"N": "Orphan"}) == {}
print("F-09 category without history OK")

# --- Forecast table accepts the new model name and still rejects unknown ones ---
f = Forecast(uuid.uuid4(), "X", "ST1", last + timedelta(weeks=1), "category_average", 16, True)
assert f.provisional and f.model == "category_average"
try:
    Forecast(uuid.uuid4(), "X", "ST1", last + timedelta(weeks=1), "random", 16)
    raise SystemExit("unknown model should be rejected")
except ValueError:
    pass
print("Forecast model names OK")

# --- T-07 on the sample data ---
D = Path("data/sample")
sales = import_sales(D / "sales_sample.csv")
weekly_units = {key: totals[0] for key, totals in sales.weekly.items()}
skus = {s.sku_id: s for s in load_skus(D / "sku_master.csv")}
sku_category = {k: s.category for k, s in skus.items()}
promos, holidays = load_promotions(D / "promotions_sample.csv"), load_holidays(D / "holidays_sample.csv")
no_model = {c: False for c in set(sku_category.values())}
forecasts = run_forecast_all(weekly_units, sku_category, promos, holidays, no_model)
rows = to_forecast_rows(uuid.uuid4(), forecasts)
assert len(rows) == 24 * 8 + 6 * 8 and sum(r.provisional for r in rows) == 48

bev = [u for (sku, _st, _w), u in weekly_units.items() if sku in ("SKU001", "SKU002", "SKU003")]
expected = (sum(bev) / len(bev) * 0.8)                       # independent hand calculation
new_rows = [r for r in rows if r.sku_id == "SKU009" and r.store_id == "ST01"]
assert len(new_rows) == 8 and all(r.provisional for r in new_rows)
assert all(r.model == "category_average" for r in new_rows)
assert all(r.units == Decimal(str(expected)).quantize(Decimal("0.01")) for r in new_rows)
assert not any(r.provisional for r in rows if r.sku_id == "SKU001")
print("T-07 OK: SKU009 provisional units =", new_rows[0].units)

# --- planner and workflow carry the drivers ---
last_week = max(w for (_s, _st, w) in weekly_units)
planner = ReplenishmentPlanner(skus, load_inventory(D / "inventory_sample.csv"), sales.daily,
                               last_week + timedelta(weeks=1))
orders = planner.plan(forecast_totals(forecasts), provisional_series(forecasts))
assert all(len(o.drivers) == 3 for o in orders)
new_order = next(o for o in orders if o.sku_id == "SKU009" and o.store_id == "ST01")
assert "provisional" in new_order.drivers[0]
assert new_order.decision.order_qty % skus["SKU009"].case_pack == 0
assert planner.skipped == ["SKU009/ST02: no inventory record", "SKU009/ST03: no inventory record",
                           "SKU010/ST02: no inventory record", "SKU010/ST03: no inventory record"]
workflow = ApprovalWorkflow(InMemoryRecommendationStore())
recs = [workflow.submit(o.sku_id, o.store_id, o.decision, o.drivers) for o in orders]
assert all(r.drivers == list(o.drivers) and len(r.drivers) == 3 for r, o in zip(recs, orders))
print("drivers stored with", len(recs), "recommendations OK")
print("ALL DAY 12 CHECKS PASSED")