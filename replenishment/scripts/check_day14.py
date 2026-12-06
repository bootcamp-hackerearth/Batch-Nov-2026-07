"""Quick Day 14 checks: rules R-04 to R-08 enforced, plus the R-07 decision log (plain asserts).

Needs the sample data:  python -m scripts.make_sample
"""
import dataclasses
import io
import tempfile
import uuid
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from app.accuracy.decision_log import DecisionLog
from app.accuracy.report import build_report
from app.ingest.importer import import_sales
from app.ingest.reference import load_holidays, load_promotions, load_skus
from app.jobs.pipeline import ReplenishmentPipeline
from app.models.forecast_rules import (
    verify_has_forecast, verify_horizon, verify_model_choice, verify_no_negative_units,
    verify_provisional_flags,
)
from app.models.lifecycle import discontinued_series
from app.models.new_product import forecast_new_products
from app.models.runner import run_forecast_all, to_forecast_rows
from app.replenish.rule_checks import (
    DiscontinuedSkuViolation, HorizonRuleViolation, ModelChoiceViolation, NegativeUnitsViolation,
    ProvisionalRuleViolation, ReplenishmentRuleError,
)

LAST = date(2026, 11, 30)                      # a Monday


def series(sku, n_weeks, units=10, store="ST1", ends=LAST):
    return {(sku, store, ends - timedelta(weeks=k)): units for k in range(n_weeks)}


def must_raise(exc_type, rule_id, call):
    try:
        call()
    except exc_type as exc:
        assert exc.rule_id == rule_id, exc.rule_id
        assert isinstance(exc, ReplenishmentRuleError)
        return exc
    raise SystemExit(f"{rule_id}: expected {exc_type.__name__}")


# --- R-04: provisional exactly when history is under 8 weeks ---
data = {}
data.update(series("EST", 8))                  # 8 weeks: established
data.update(series("NEW", 7))                  # 7 weeks: provisional
cats = {"EST": "Cat", "NEW": "Cat"}
run_id = uuid.uuid4()
rows = to_forecast_rows(run_id, forecast_new_products(data, cats))
assert {r.sku_id for r in rows} == {"NEW"} and all(r.provisional for r in rows)
verify_provisional_flags(data, rows)                                          # passes
not_flagged = [dataclasses.replace(r, provisional=False) for r in rows]
must_raise(ProvisionalRuleViolation, "R-04", lambda: verify_provisional_flags(data, not_flagged))
wrong_model = [dataclasses.replace(r, model="baseline") for r in rows]
must_raise(ProvisionalRuleViolation, "R-04", lambda: verify_provisional_flags(data, wrong_model))
established_flagged = to_forecast_rows(run_id, {("EST", "ST1", LAST + timedelta(weeks=1)): (5.0, "category_average")})
must_raise(ProvisionalRuleViolation, "R-04", lambda: verify_provisional_flags(data, established_flagged))
print("R-04 OK: 7 weeks provisional, 8 weeks not")

# --- R-05: negative units only in the returns feed ---
sales_csv = "sku_id,store_id,sale_date,units,net_sales\nS1,ST1,2026-11-30,5,100\nS1,ST1,2026-12-01,-2,-40\n"
normal = import_sales(io.StringIO(sales_csv))
assert normal.rows_loaded == 1 and normal.rows_rejected == 1 and "negative units" in normal.reasons[0]
returns = import_sales(io.StringIO(sales_csv), returns_feed=True)
assert returns.rows_loaded == 2
assert returns.weekly[("S1", "ST1", date(2026, 11, 30))][0] == 3             # weekly total hides the -2
verify_no_negative_units(normal.daily)                                        # passes
must_raise(NegativeUnitsViolation, "R-05", lambda: verify_no_negative_units(returns.daily))
print("R-05 OK: importer rejects, and returns data cannot reach the forecast")

# --- R-06: exactly 8 consecutive weeks ---
D = Path("data/sample")
sales = import_sales(D / "sales_sample.csv")
weekly_units = {k: v[0] for k, v in sales.weekly.items()}
skus = {s.sku_id: s for s in load_skus(D / "sku_master.csv")}
sku_category = {k: s.category for k, s in skus.items()}
promos, holidays = load_promotions(D / "promotions_sample.csv"), load_holidays(D / "holidays_sample.csv")
no_model = {c: False for c in set(sku_category.values())}
forecasts = run_forecast_all(weekly_units, sku_category, promos, holidays, no_model)
all_rows = to_forecast_rows(run_id, forecasts)
verify_horizon(all_rows)                                                      # passes
must_raise(HorizonRuleViolation, "R-06", lambda: verify_horizon(all_rows[1:]))            # one week missing
gap = [dataclasses.replace(r, week_start=r.week_start + timedelta(weeks=1)) if i == 3 else r
       for i, r in enumerate(all_rows[:8])]                                               # one week shifted
must_raise(HorizonRuleViolation, "R-06", lambda: verify_horizon(gap))
six_week = to_forecast_rows(run_id, run_forecast_all(weekly_units, sku_category, promos, holidays,
                                                     no_model, horizon_weeks=6))
must_raise(HorizonRuleViolation, "R-06", lambda: verify_horizon(six_week))
print("R-06 OK: 8 consecutive weeks for", len({(r.sku_id, r.store_id) for r in all_rows}), "SKU-stores")

# --- R-07: model only where it beat the baseline ---
good = {"Cat": {"baseline_wape": 20.0, "model_wape": 15.0, "accepted": True, "series": 3}}
lgbm = {("S1", "ST1", LAST): (5.0, "lgbm_Cat")}
base = {("S1", "ST1", LAST): (5.0, "baseline")}
verify_model_choice(good, lgbm, {"S1": "Cat"})
verify_model_choice({"Cat": {**good["Cat"], "accepted": False, "model_wape": 25.0}}, base, {"S1": "Cat"})
must_raise(ModelChoiceViolation, "R-07", lambda: verify_model_choice(
    {"Cat": {**good["Cat"], "accepted": False, "model_wape": 25.0}}, lgbm, {"S1": "Cat"}))   # not accepted
must_raise(ModelChoiceViolation, "R-07", lambda: verify_model_choice(good, base, {"S1": "Cat"}))   # accepted, ignored
must_raise(ModelChoiceViolation, "R-07", lambda: verify_model_choice(
    {"Cat": {**good["Cat"], "model_wape": None}}, lgbm, {"S1": "Cat"}))                         # WAPE undefined
must_raise(ModelChoiceViolation, "R-07", lambda: verify_model_choice(good, lgbm, {"S1": "Other"}))  # wrong category
real = build_report(weekly_units, sku_category, promos, holidays)
verify_model_choice(real, run_forecast_all(weekly_units, sku_category, promos, holidays,
                                           {c: r["accepted"] for c, r in real.items()}), sku_category)
print("R-07 rule OK on made-up and real results")

with tempfile.TemporaryDirectory() as tmp:
    log = DecisionLog(Path(tmp) / "logs" / "model_decisions.jsonl")
    assert log.read() == []
    assert log.record(real) == 3
    log.record({"Beverages": {"baseline_wape": 10.0, "model_wape": 12.0, "accepted": False}})
    entries = log.read()
    assert len(entries) == 4 and entries[-1]["used"] == "baseline" and entries[-1]["accepted"] is False
    assert {e["used"] for e in entries[:3]} == {f"lgbm_{c}" for c in real}
    assert len((Path(tmp) / "logs" / "model_decisions.jsonl").read_text().splitlines()) == 4
print("R-07 decision log OK: appended and read back")

# --- R-08: discontinued SKU-stores get no forecast and no recommendation ---
mix = {}
mix.update(series("ACTIVE", 20))
mix.update(series("EDGE_IN", 20, ends=LAST - timedelta(weeks=7)))             # last sale 7 weeks ago
mix.update(series("EDGE_OUT", 20, ends=LAST - timedelta(weeks=8)))            # last sale 8 weeks ago
mix.update(series("ZERO", 20, units=0))
assert discontinued_series(mix) == {("EDGE_OUT", "ST1"), ("ZERO", "ST1")}
dropped = {k: v for k, v in weekly_units.items()
           if not (k[0] == "SKU006" and k[1] == "ST03" and k[2] > LAST - timedelta(weeks=10))}
assert discontinued_series(dropped) == {("SKU006", "ST03")}
fc = run_forecast_all(dropped, sku_category, promos, holidays, no_model)
assert not any(sku == "SKU006" and st == "ST03" for (sku, st, _w) in fc)
assert len(fc) == 23 * 8 + 6 * 8
assert build_report(dropped, sku_category, promos, holidays)["Snacks"]["series"] == 8
series_with_forecast = {(s, st) for (s, st, _w) in fc}
verify_has_forecast("SKU001", "ST01", series_with_forecast)                   # passes
exc = must_raise(DiscontinuedSkuViolation, "R-08", lambda: verify_has_forecast("SKU006", "ST03", series_with_forecast))
assert "no recommendation" in str(exc)
print("R-08 OK: stopped SKU-store has no forecast, so no recommendation")

# --- pipeline: all rules run, a failing check never replaces the last good forecast ---
with tempfile.TemporaryDirectory() as tmp:
    pipeline = ReplenishmentPipeline("data/sample", str(Path(tmp) / "models"),
                                     decision_log_path=str(Path(tmp) / "decisions.jsonl"))
    message = pipeline.retrain_and_forecast()
    assert message.startswith("240 forecast rows")
    assert len(DecisionLog(Path(tmp) / "decisions.jsonl").read()) == 3
    good_forecast = pipeline._forecasts
    with mock.patch("app.jobs.pipeline.verify_horizon", side_effect=HorizonRuleViolation("forced")):
        try:
            pipeline.retrain_and_forecast()
            raise SystemExit("the failing check should stop the retrain")
        except HorizonRuleViolation:
            pass
    assert pipeline._forecasts is good_forecast                               # old forecast kept
    assert len(DecisionLog(Path(tmp) / "decisions.jsonl").read()) == 3        # nothing logged for the bad run
    with mock.patch("app.jobs.pipeline.verify_has_forecast",
                    side_effect=DiscontinuedSkuViolation("forced")):
        blocked = pipeline.generate_recommendations()
    assert blocked.startswith("0 recommendations") and "20 rule violations" in blocked
print("pipeline OK")
print("ALL DAY 14 CHECKS PASSED")
