"""R-01 to R-08 enforcement: rule_checks, forecast_rules and lifecycle."""
import dataclasses
import io
import uuid
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.domain.sku import SKU
from app.ingest.importer import import_sales
from app.models.forecast_rules import (
    verify_has_forecast, verify_horizon, verify_model_choice, verify_no_negative_units,
    verify_provisional_flags,
)
from app.models.lifecycle import discontinued_series
from app.models.new_product import forecast_new_products
from app.models.runner import run_forecast_all, to_forecast_rows
from app.replenish.planner import PlannedOrder
from app.replenish.rule_checks import (
    ApprovalRuleViolation, DiscontinuedSkuViolation, HorizonRuleViolation, ModelChoiceViolation,
    NegativeUnitsViolation, OrderQuantityRuleViolation, ProvisionalRuleViolation, ReplenishmentRuleError,
    SafetyStockRuleViolation, verify_order,
)
from app.replenish.rules import reorder_decision

LAST = date(2026, 11, 30)


def series(sku, n_weeks, units=10, store="ST1", ends=LAST):
    return {(sku, store, ends - timedelta(weeks=k)): units for k in range(n_weeks)}


# ---------------------------------------------------------------- R-01, R-02, R-03
@pytest.fixture
def sku():
    return SKU("S1", "Cat", 6, 12, 5, "45")


@pytest.fixture
def good():
    return reorder_decision(412, 4.0, 5, 12, 6, 45, 20, 10)


def test_a_correct_order_passes(good, sku):
    verify_order(PlannedOrder("S1", "ST1", good, (), 4.0), sku)


def test_exception_family_and_rule_ids():
    ids = {ApprovalRuleViolation: "R-01", SafetyStockRuleViolation: "R-02", OrderQuantityRuleViolation: "R-03",
           ProvisionalRuleViolation: "R-04", NegativeUnitsViolation: "R-05", HorizonRuleViolation: "R-06",
           ModelChoiceViolation: "R-07", DiscontinuedSkuViolation: "R-08"}
    for cls, rule_id in ids.items():
        assert issubclass(cls, ReplenishmentRuleError) and cls.rule_id == rule_id
        assert str(cls("text")) == f"[{rule_id}] text"


def test_r02_a_different_z_is_caught(sku):
    wrong = reorder_decision(412, 4.0, 5, 12, 6, 45, 20, 10, z=1.5)
    with pytest.raises(SafetyStockRuleViolation, match="1.65"):
        verify_order(PlannedOrder("S1", "ST1", wrong, (), 4.0), sku)


def test_r01_a_different_threshold_is_caught():
    sku130 = SKU("S1", "Cat", 6, 12, 5, "130")
    wrong = reorder_decision(412, 4.0, 5, 12, 6, 130, 20, 10, threshold=100000)
    assert wrong.status == "auto_approved"                                   # 52,260 INR
    with pytest.raises(ApprovalRuleViolation, match="pending"):
        verify_order(PlannedOrder("S1", "ST1", wrong, (), 4.0), sku130)


def test_r01_a_wrong_order_value_is_caught(good, sku):
    with pytest.raises(ApprovalRuleViolation, match="qty x unit cost"):
        verify_order(PlannedOrder("S1", "ST1", dataclasses.replace(good, order_value=Decimal("1.00")), (), 4.0), sku)


@pytest.mark.parametrize("qty, value", [(400, "18000.00"), (6, "270.00")])
def test_r03_pack_and_moq_are_caught(good, sku, qty, value):
    broken = dataclasses.replace(good, order_qty=qty, order_value=Decimal(value))
    with pytest.raises(OrderQuantityRuleViolation):
        verify_order(PlannedOrder("S1", "ST1", broken, (), 4.0), sku)


# ---------------------------------------------------------------- R-04
def test_r04_provisional_exactly_below_eight_weeks():
    data = {**series("EST", 8), **series("NEW", 7)}
    cats = {"EST": "Cat", "NEW": "Cat"}
    rows = to_forecast_rows(uuid.uuid4(), forecast_new_products(data, cats))
    assert {r.sku_id for r in rows} == {"NEW"} and all(r.provisional for r in rows)
    verify_provisional_flags(data, rows)


@pytest.mark.parametrize("change", [{"provisional": False}, {"model": "baseline"}])
def test_r04_wrong_flag_or_model_is_caught(change):
    data = {**series("EST", 8), **series("NEW", 7)}
    rows = to_forecast_rows(uuid.uuid4(), forecast_new_products(data, {"EST": "Cat", "NEW": "Cat"}))
    with pytest.raises(ProvisionalRuleViolation):
        verify_provisional_flags(data, [dataclasses.replace(r, **change) for r in rows])


def test_r04_an_established_series_must_not_be_provisional():
    data = series("EST", 8)
    rows = to_forecast_rows(uuid.uuid4(), {("EST", "ST1", LAST + timedelta(weeks=1)): (5.0, "category_average")})
    with pytest.raises(ProvisionalRuleViolation):
        verify_provisional_flags(data, rows)


# ---------------------------------------------------------------- R-05
def test_r05_returns_cannot_reach_the_forecast():
    text = "sku_id,store_id,sale_date,units,net_sales\nS1,ST1,2026-11-30,5,100\nS1,ST1,2026-12-01,-2,-40\n"
    normal, returns = import_sales(io.StringIO(text)), import_sales(io.StringIO(text), returns_feed=True)
    assert returns.weekly[("S1", "ST1", date(2026, 11, 30))][0] == 3             # the weekly total hides the -2
    verify_no_negative_units(normal.daily)
    with pytest.raises(NegativeUnitsViolation, match="returns feed"):
        verify_no_negative_units(returns.daily)


# ---------------------------------------------------------------- R-06
def test_r06_eight_consecutive_weeks(weekly_units, sku_category, promotions, holidays, baseline_only):
    rows = to_forecast_rows(uuid.uuid4(), run_forecast_all(weekly_units, sku_category, promotions, holidays, baseline_only))
    verify_horizon(rows)
    with pytest.raises(HorizonRuleViolation, match="not 8"):
        verify_horizon(rows[1:])
    shifted = [dataclasses.replace(r, week_start=r.week_start + timedelta(weeks=1)) if i == 3 else r
               for i, r in enumerate(rows[:8])]
    with pytest.raises(HorizonRuleViolation, match="consecutive"):
        verify_horizon(shifted)


def test_r06_a_six_week_forecast_is_caught(weekly_units, sku_category, promotions, holidays, baseline_only):
    six = run_forecast_all(weekly_units, sku_category, promotions, holidays, baseline_only, horizon_weeks=6)
    with pytest.raises(HorizonRuleViolation):
        verify_horizon(to_forecast_rows(uuid.uuid4(), six))


# ---------------------------------------------------------------- R-07
GOOD = {"Cat": {"baseline_wape": 20.0, "model_wape": 15.0, "accepted": True, "series": 3}}
LGBM = {("S1", "ST1", LAST): (5.0, "lgbm_Cat")}
BASE = {("S1", "ST1", LAST): (5.0, "baseline")}


def test_r07_valid_choices_pass():
    verify_model_choice(GOOD, LGBM, {"S1": "Cat"})
    verify_model_choice({"Cat": {**GOOD["Cat"], "accepted": False, "model_wape": 25.0}}, BASE, {"S1": "Cat"})
    verify_model_choice({}, BASE, {"S1": "Cat"})                                 # no evidence: baseline is fine
    verify_model_choice(GOOD, {("S1", "ST1", LAST): (5.0, "category_average")}, {"S1": "Cat"})


@pytest.mark.parametrize("accuracy, forecasts, categories", [
    ({"Cat": {**GOOD["Cat"], "accepted": False, "model_wape": 25.0}}, LGBM, {"S1": "Cat"}),   # model not accepted
    (GOOD, BASE, {"S1": "Cat"}),                                                               # accepted but ignored
    ({"Cat": {**GOOD["Cat"], "model_wape": None}}, LGBM, {"S1": "Cat"}),                      # WAPE undefined
    ({"Cat": {**GOOD["Cat"], "model_wape": 30.0}}, LGBM, {"S1": "Cat"}),                      # worse than baseline
    ({}, LGBM, {"S1": "Cat"}),                                                                 # no accuracy result
    (GOOD, LGBM, {"S1": "Other"}),                                                             # wrong category
])
def test_r07_violations(accuracy, forecasts, categories):
    with pytest.raises(ModelChoiceViolation):
        verify_model_choice(accuracy, forecasts, categories)


def test_r07_real_results(accuracy_report, forecasts, sku_category):
    verify_model_choice(accuracy_report, forecasts, sku_category)


# ---------------------------------------------------------------- R-08
def test_r08_discontinued_boundary():
    data = {**series("ACTIVE", 20), **series("EDGE_IN", 20, ends=LAST - timedelta(weeks=7)),
            **series("EDGE_OUT", 20, ends=LAST - timedelta(weeks=8)), **series("ZERO", 20, units=0)}
    assert discontinued_series(data) == {("EDGE_OUT", "ST1"), ("ZERO", "ST1")}
    assert discontinued_series({}) == set()


def test_r08_stopped_series_get_no_forecast(weekly_units, sku_category, promotions, holidays, baseline_only):
    dropped = {k: v for k, v in weekly_units.items()
               if not (k[0] == "SKU006" and k[1] == "ST03" and k[2] > LAST - timedelta(weeks=10))}
    assert discontinued_series(dropped) == {("SKU006", "ST03")}
    fc = run_forecast_all(dropped, sku_category, promotions, holidays, baseline_only)
    assert not any(s == "SKU006" and st == "ST03" for (s, st, _w) in fc)
    assert len(fc) == 23 * 8 + 6 * 8
    present = {(s, st) for (s, st, _w) in fc}
    verify_has_forecast("SKU001", "ST01", present)
    with pytest.raises(DiscontinuedSkuViolation, match="no recommendation"):
        verify_has_forecast("SKU006", "ST03", present)
