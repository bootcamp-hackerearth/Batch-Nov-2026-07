"""Quick Day 11 checks: F-06 planner and F-07 approval workflow (plain asserts).

Needs the sample data:  python -m scripts.make_sample
"""
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from app.approval.workflow import (
    ApprovalWorkflow, InMemoryRecommendationStore, InvalidRequest, NotPending,
    ReasonRequired, RecommendationStore, UnknownRecommendation, WorkflowError,
)
from app.domain.sku import SKU
from app.ingest.importer import import_sales
from app.ingest.reference import load_holidays, load_inventory, load_promotions, load_skus
from app.models.runner import run_forecast
from app.replenish.planner import ReplenishmentPlanner, forecast_totals
from app.replenish.rules import ReorderDecision

FIXED_NOW = datetime(2026, 12, 3, 6, 0, tzinfo=timezone.utc)


def make_workflow():
    return ApprovalWorkflow(InMemoryRecommendationStore(), clock=lambda: FIXED_NOW)


def decision_with_value(value):
    return ReorderDecision(7.36, 14.76, 51.55, 24, Decimal(value), "x")


# --- inheritance and overriding ---
assert issubclass(ReasonRequired, InvalidRequest) and issubclass(InvalidRequest, WorkflowError)
assert [c.status_code for c in (WorkflowError, InvalidRequest, ReasonRequired,
                                UnknownRecommendation, NotPending)] == [400, 400, 400, 404, 409]
print("MRO:", [c.__name__ for c in ReasonRequired.__mro__][:4])
try:
    RecommendationStore()
    raise SystemExit("abstract store should not be creatable")
except TypeError:
    pass
assert isinstance(InMemoryRecommendationStore(), RecommendationStore)
print("error hierarchy and abstract store OK")

# --- T-04 / T-05: approval threshold boundary ---
wf = make_workflow()
assert wf.submit("S1", "ST1", decision_with_value("50000.00")).status == "auto_approved"
assert wf.submit("S1", "ST2", decision_with_value("50001.00")).status == "pending"
print("T-04 and T-05 OK")

# --- approve and reject flow ---
wf = make_workflow()
a = wf.submit("S1", "ST1", decision_with_value("60000.00"))
b = wf.submit("S2", "ST1", decision_with_value("70000.00"))
assert [r.rec_id for r in wf.list_by_status("pending")] == [a.rec_id, b.rec_id]
assert wf.decide(a.rec_id, "approve", "cm_priya").status == "approved"
assert wf.decide(str(b.rec_id), "reject", "cm_priya", "  Over   budget ").status == "rejected"
history = wf._store.approvals_for(b.rec_id)
assert len(history) == 1 and history[0].reason == "Over budget"
assert history[0].decision == "reject" and history[0].approver == "cm_priya"
assert history[0].decided_at == FIXED_NOW
assert wf.list_by_status("pending") == []
print("approve and reject flow OK")

# --- T-08: reject without reason -> 400, nothing changes ---
wf = make_workflow()
rec = wf.submit("S1", "ST1", decision_with_value("60000.00"))
for bad_reason in ("", "   ", None):
    try:
        wf.decide(rec.rec_id, "reject", "cm_priya", bad_reason)
        raise SystemExit("expected ReasonRequired")
    except ReasonRequired as exc:
        assert exc.status_code == 400
assert rec.status == "pending" and wf._store.approvals_for(rec.rec_id) == []
print("T-08 OK")

# --- T-09: decision on a decided recommendation -> 409, nothing changes ---
wf.decide(rec.rec_id, "approve", "cm_priya")
for action in ("approve", "reject"):
    try:
        wf.decide(rec.rec_id, action, "cm_priya", "second try")
        raise SystemExit("expected NotPending")
    except NotPending as exc:
        assert exc.status_code == 409
assert rec.status == "approved" and len(wf._store.approvals_for(rec.rec_id)) == 1
auto = wf.submit("S1", "ST9", decision_with_value("100.00"))
try:
    wf.decide(auto.rec_id, "approve", "cm_priya")
    raise SystemExit("auto_approved is final")
except NotPending:
    pass
print("T-09 and final states OK")

# --- 404 and 400 cases ---
for unknown in (uuid.uuid4(), "not-a-uuid"):
    try:
        wf.decide(unknown, "approve", "cm_priya")
        raise SystemExit("expected UnknownRecommendation")
    except UnknownRecommendation as exc:
        assert exc.status_code == 404
fresh = wf.submit("S3", "ST1", decision_with_value("60000.00"))
for args in (("maybe", "cm_priya", "x"), ("approve", "  ", "")):
    try:
        wf.decide(fresh.rec_id, *args)
        raise SystemExit("expected InvalidRequest")
    except InvalidRequest as exc:
        assert exc.status_code == 400
assert fresh.status == "pending"
try:
    wf.list_by_status("bogus")
    raise SystemExit("expected InvalidRequest")
except InvalidRequest:
    pass
print("404 and 400 cases OK")

# --- planner: sigma_daily by hand ---
origin = date(2026, 12, 7)
daily = {}
for k in range(1, 29):
    daily[("S1", "ST1", origin - timedelta(days=k))] = 8      # 28 days of 8, 28 days of 0
sku = SKU("S1", "Beverages", 6, 12, 5, "45")
planner = ReplenishmentPlanner({"S1": sku}, {("S1", "ST1"): (20, 10)}, daily, origin)
assert planner.sigma_daily("S1", "ST1") == 4.0           # mean 4, every day is 4 away
assert planner.sigma_daily("S1", "ST9") == 0.0
print("sigma_daily OK")

# --- planner end to end: sigma 4, lead 5 -> safety stock 14.76 (T-02), 402 units ---
orders = planner.plan({("S1", "ST1"): 412})
assert len(orders) == 1
d = orders[0].decision
assert d.safety_stock == 14.76 and d.reorder_point == 51.55
assert d.order_qty == 402 and d.order_value == Decimal("18090.00") and d.status == "auto_approved"
assert planner.plan({("S1", "ST1"): 100}) == []          # 412 not needed: position 30 >= rp
print("planner OK:", d)

# --- R-08 and missing data ---
assert planner.plan({}) == []                              # no forecast rows -> no recommendation
planner.plan({("S1", "ST2"): 412, ("S9", "ST1"): 412})
assert planner.skipped == ["S1/ST2: no inventory record", "S9/ST1: unknown SKU"]
print("R-08 and skipped list OK")

# --- run_forecast: model choice follows R-07 ---
D = Path("data/sample")
sales = import_sales(D / "sales_sample.csv")
weekly_units = {key: totals[0] for key, totals in sales.weekly.items()}
sku_category = {s.sku_id: s.category for s in load_skus(D / "sku_master.csv")}
promos, holidays = load_promotions(D / "promotions_sample.csv"), load_holidays(D / "holidays_sample.csv")
none_ok = {c: False for c in set(sku_category.values())}
base_fc = run_forecast(weekly_units, sku_category, promos, holidays, none_ok)
assert len(base_fc) == 24 * 8 and {m for _u, m in base_fc.values()} == {"baseline"}
last = max(w for (_s, _st, w) in weekly_units)
assert min(w for (_s, _st, w) in base_fc) == last + timedelta(weeks=1)
assert not any(sku in ("SKU009", "SKU010") for (sku, _st, _w) in base_fc)   # F-09 later
all_ok = {c: True for c in set(sku_category.values())}
ml_fc = run_forecast(weekly_units, sku_category, promos, holidays, all_ok)
assert {m for _u, m in ml_fc.values()} == {"lgbm_Beverages", "lgbm_Dairy", "lgbm_Snacks"}
assert all(u >= 0 for u, _m in ml_fc.values())
print("run_forecast model choice OK")

# --- full sample pipeline numbers ---
inventory = load_inventory(D / "inventory_sample.csv")
skus = {s.sku_id: s for s in load_skus(D / "sku_master.csv")}
sample_planner = ReplenishmentPlanner(skus, inventory, sales.daily, last + timedelta(weeks=1))
sample_orders = sample_planner.plan(forecast_totals(ml_fc))
assert len(sample_orders) == 18 and sample_planner.skipped == []
assert all(o.decision.order_qty % skus[o.sku_id].case_pack == 0 for o in sample_orders)   # R-03
assert all(o.decision.order_qty >= skus[o.sku_id].moq for o in sample_orders)             # R-03
print("sample pipeline OK:", len(sample_orders), "recommendations")
print("ALL DAY 11 CHECKS PASSED")