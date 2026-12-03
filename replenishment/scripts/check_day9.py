"""Quick Day 9 checks: F-02 FeatureBuilder and F-03 SeasonalNaiveBaseline (plain asserts)."""
import io
from datetime import date, timedelta

from app.features.features import FEATURE_COLUMNS, FeatureBuilder, Promotion
from app.ingest.importer import import_sales
from app.models.baseline import SeasonalNaiveBaseline

t = date(2026, 12, 7)  # a Monday


def wk(n):
    """The Monday n weeks before t."""
    return t - timedelta(weeks=n)


# --- F-02: hand-calculated feature row ---
units = {
    ("S1", "ST1", wk(1)): 10,
    ("S1", "ST1", wk(2)): 20,
    ("S1", "ST1", wk(3)): 30,
    ("S1", "ST1", wk(4)): 40,
    ("S1", "ST1", wk(52)): 7,
}
promos = [
    Promotion(date(2026, 12, 8), date(2026, 12, 10), sku_id="S1"),      # 3 days -> counts
    Promotion(date(2026, 12, 14), date(2026, 12, 15), sku_id="S1"),     # only 2 days
    Promotion(date(2026, 12, 8), date(2026, 12, 10), sku_id="OTHER"),   # other SKU
]
holidays = {date(2026, 12, 25)}
fb = FeatureBuilder(units, promos, holidays)
row = fb.build("S1", "ST1", t)
assert row.lag_1w == 10 and row.lag_4w == 40 and row.lag_52w == 7
assert row.rolling_mean_4w == 25          # (10+20+30+40)/4
assert row.week_of_year == 50
assert row.promo_flag == 1 and row.holiday_flag == 0
print("feature row OK:", row.features())

assert fb.build("S1", "ST1", date(2026, 12, 14)).promo_flag == 0    # 2-day promo
assert fb.build("S2", "ST1", t).promo_flag == 0                     # no promo for S2
assert fb.build("S1", "ST1", date(2026, 12, 21)).holiday_flag == 1  # week with 25 Dec
assert fb.build("S1", "ST1", date(2026, 12, 28)).week_of_year == 53
print("promo, holiday and week_of_year rules OK")

# --- F-02: 60-week synthetic dataset ---
start = date(2026, 1, 5)  # a Monday
series = {("S1", "ST1", start + timedelta(weeks=i)): i + 1 for i in range(60)}
fb60 = FeatureBuilder(series)
rows = fb60.build_series("S1", "ST1", start, start + timedelta(weeks=59))
assert len(rows) == 60
assert tuple(rows[0].features()) == FEATURE_COLUMNS
assert rows[51].lag_52w == 0            # history missing: 0
assert rows[52].lag_52w == 1            # week 0 had 1 unit
assert rows[0].lag_1w == 0 and rows[0].rolling_mean_4w == 0
print("60-week dataset OK:", len(rows), "rows,", len(FEATURE_COLUMNS), "feature columns")

# --- F-03 class: same hand-calculated case as Day 8 ---
hist = {}
for k in range(53, 57):
    hist[wk(k)] = 10        # year-ago 4 weeks: 40
for k in range(1, 5):
    hist[wk(k)] = 15        # last 4 weeks: 60
hist[wk(52)] = 20
hist[wk(51)] = 40
base = SeasonalNaiveBaseline(hist)
assert base.forecast_week(t) == 30.0
horizon = base.forecast_horizon(t, horizon_weeks=2)
assert horizon == {t: 30.0, t + timedelta(weeks=1): 60.0}
assert len(base.forecast_horizon(t)) == 8       # default horizon from config
print("baseline class OK:", horizon)

# --- classes built straight from the importer (F-01 -> F-02 / F-03) ---
res = import_sales(io.StringIO(
    "sku_id,store_id,sale_date,units,net_sales\n"
    "SKU001,ST01,2026-11-30,5,250.00\n"
    "SKU001,ST01,2026-12-01,3,150.00\n"
    "SKU001,ST01,2026-12-07,6,300.00\n"
))
fb2 = FeatureBuilder.from_import(res)
assert fb2.build("SKU001", "ST01", date(2026, 12, 7)).lag_1w == 8
assert SeasonalNaiveBaseline.from_import(res, "SKU001", "ST01").forecast_week(date(2026, 12, 7)) == 0
print("from_import OK")
print("ALL DAY 9 CHECKS PASSED")