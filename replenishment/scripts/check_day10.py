"""Quick Day 10 checks: F-04 LightGBM per category and F-05 accuracy report (plain asserts).

Needs the sample data:  python -m scripts.make_sample
"""
import tempfile
from datetime import date, timedelta
from pathlib import Path

from app.accuracy.report import build_report, decide
from app.accuracy.wape import wape
from app.features.features import FEATURE_COLUMNS, FeatureBuilder
from app.ingest.importer import import_sales
from app.ingest.reference import load_holidays, load_promotions, load_skus
from app.models.lgbm import LightGBMForecaster

DATA = Path("data/sample")

# --- WAPE: unrounded value for decisions (T-06 still gives 18.2) ---
assert wape([10, 12], [9, 15]) == 18.2
assert abs(wape([10, 12], [9, 15], digits=None) - 18.181818) < 1e-4
print("wape digits OK")

# --- R-07 acceptance rule ---
assert decide(20.0, 15.0) is True
assert decide(15.0, 15.0) is False        # not lower -> baseline
assert decide(10.0, 15.0) is False
assert decide(None, 10.0) is False        # undefined baseline
assert decide(10.0, None) is False        # undefined model
print("R-07 decide OK")

# --- model object: train, save, load, read-only properties ---
t = date(2026, 12, 7)
weekly = {("S1", "ST1", t - timedelta(weeks=k)): 10 + k for k in range(1, 20)}
builder = FeatureBuilder(weekly)
rows = [builder.build("S1", "ST1", t - timedelta(weeks=k)) for k in range(1, 12)]
targets = [weekly[("S1", "ST1", r.week_start)] for r in rows]
m = LightGBMForecaster("Beverages")
assert not m.is_trained and m.name == "lgbm_Beverages"
m.train(rows, targets, trained_on=date(2026, 12, 3))
with tempfile.TemporaryDirectory() as tmp:
    path = m.save(tmp)
    assert path.name == "lgbm_Beverages.joblib"
    loaded = LightGBMForecaster.load(path)
assert loaded.trained_on == date(2026, 12, 3)
assert loaded.feature_list == FEATURE_COLUMNS
assert loaded.predict(rows) == m.predict(rows)
assert all(p >= 0 for p in m.predict(rows))
try:
    m.category = "Other"
    raise SystemExit("category should be read-only")
except AttributeError:
    pass
print("model save/load and read-only properties OK")

# --- full report on the sample data ---
result = import_sales(DATA / "sales_sample.csv")
weekly_units = {key: totals[0] for key, totals in result.weekly.items()}
sku_category = {s.sku_id: s.category for s in load_skus(DATA / "sku_master.csv")}
promos = load_promotions(DATA / "promotions_sample.csv")
holidays = load_holidays(DATA / "holidays_sample.csv")
with tempfile.TemporaryDirectory() as tmp:
    report = build_report(weekly_units, sku_category, promos, holidays, model_dir=tmp)
    files = sorted(p.name for p in Path(tmp).iterdir())
assert set(report) == {"Beverages", "Dairy", "Snacks"}
assert files == ["lgbm_Beverages.joblib", "lgbm_Dairy.joblib", "lgbm_Snacks.joblib"]
for category, r in report.items():
    assert set(r) == {"baseline_wape", "model_wape", "accepted", "series"}
    assert r["accepted"] == (r["model_wape"] < r["baseline_wape"])
assert report["Beverages"]["series"] == 9      # SKU009 (5 weeks) left out for F-09
assert report["Dairy"]["series"] == 6
print("report OK:", report)

# --- independent hand calculation of the Dairy baseline WAPE ---
# 60 weeks of data: the 4 weeks one year before the holdout origin do not exist, so the
# level ratio falls back to 1.0 and forecast = units from 52 weeks earlier.
last = max(w for (_s, _st, w) in weekly_units)
first = last - timedelta(weeks=59)
actual, forecast = [], []
for sku in ("SKU007", "SKU008"):
    for store in ("ST01", "ST02", "ST03"):
        for h in range(8):
            actual.append(weekly_units.get((sku, store, first + timedelta(weeks=52 + h)), 0))
            forecast.append(weekly_units.get((sku, store, first + timedelta(weeks=h)), 0))
hand = round(sum(abs(a - f) for a, f in zip(actual, forecast)) / sum(actual) * 100, 1)
assert hand == report["Dairy"]["baseline_wape"], (hand, report["Dairy"]["baseline_wape"])
print("hand-calculated Dairy baseline WAPE matches:", hand)

# --- same input gives the same result ---
with tempfile.TemporaryDirectory() as tmp:
    again = build_report(weekly_units, sku_category, promos, holidays, model_dir=tmp)
assert again == report
print("repeat run identical OK")
print("ALL DAY 10 CHECKS PASSED")