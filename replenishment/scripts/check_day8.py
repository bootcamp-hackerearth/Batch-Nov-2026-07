"""Quick Day 8 checks (F-03 baseline and F-01 importer). Plain asserts; pytest comes later."""
import io
from datetime import date, timedelta
from decimal import Decimal

from app.ingest.importer import InvalidHeaderError, import_sales, week_start_of
from app.models.baseline import level_ratio, seasonal_naive

t = date(2026, 12, 7)  # a Monday


def wk(n):
    """The Monday n weeks before t."""
    return t - timedelta(weeks=n)


# --- F-03 baseline: hand-calculated case ---
series = {}
for k in range(53, 57):
    series[wk(k)] = 10          # same 4 weeks a year ago: sum = 40
for k in range(1, 5):
    series[wk(k)] = 15          # last 4 weeks: sum = 60
series[wk(52)] = 20             # same week last year
assert level_ratio(series, t) == 1.5
assert seasonal_naive(series, t) == 30.0          # 20 x 1.5
print("baseline normal case OK")

# denominator 0 -> ratio 1.0
no_year_ago = {wk(52): 20, wk(1): 15}
assert level_ratio(no_year_ago, t) == 1.0
assert seasonal_naive(no_year_ago, t) == 20.0
print("baseline zero-denominator case OK")

# missing t-52 -> 0
assert seasonal_naive({}, t) == 0
print("baseline empty history OK")

# --- F-01 importer ---
assert week_start_of(date(2026, 12, 6)) == date(2026, 11, 30)   # Sunday -> its Monday
assert week_start_of(date(2026, 12, 7)) == date(2026, 12, 7)    # Monday -> itself
csv_text = (
    "sku_id,store_id,sale_date,units,net_sales\n"
    "SKU001,ST01,2026-11-30,5,250.00\n"
    "SKU001,ST01,2026-12-01,3,150.00\n"
    "SKU001,ST01,2026-12-06,4,200.00\n"
    "SKU001,ST01,2026-12-07,6,300.00\n"
    "SKU002,ST01,2026-12-01,-3,-90.00\n"
    "SKU002,ST01,2026-12-02,2,60.00\n"
)
res = import_sales(io.StringIO(csv_text))
assert res.rows_loaded == 5 and res.rows_rejected == 1          # T-01
assert any("negative units" in r for r in res.reasons)          # T-01
assert res.weekly[("SKU001", "ST01", date(2026, 11, 30))] == [12, Decimal("600.00")]
assert res.weekly[("SKU001", "ST01", date(2026, 12, 7))] == [6, Decimal("300.00")]
assert ("SKU002", "ST01", date(2026, 11, 30)) in res.weekly
print("importer T-01 and weekly aggregation OK")

# returns feed accepts negative units
ret = import_sales(io.StringIO(csv_text), returns_feed=True)
assert ret.rows_loaded == 6 and ret.rows_rejected == 0
print("returns feed OK")

# wrong header
try:
    import_sales(io.StringIO("sku,store,date,qty\nA,B,2026-12-01,1\n"))
    raise SystemExit("expected InvalidHeaderError")
except InvalidHeaderError as exc:
    print("wrong header rejected:", exc)

# other bad rows
bad = import_sales(io.StringIO(
    "sku_id,store_id,sale_date,units,net_sales\n"
    ",ST01,2026-12-01,1,10\n"
    "S1,ST01,not-a-date,1,10\n"
    "S1,ST01,2026-12-01,abc,10\n"
    "S1,ST01,2026-12-01,1,xyz\n"
))
assert bad.rows_loaded == 0 and bad.rows_rejected == 4
print(bad.reasons)
print("ALL DAY 8 CHECKS PASSED")