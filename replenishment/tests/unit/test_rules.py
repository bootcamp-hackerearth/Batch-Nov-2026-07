"""F-06 and F-08: reorder rules, case packs, approval status and explanations (BRD T-02 to T-05)."""
from decimal import Decimal

import pytest

from app.replenish.rules import (
    Driver, ReorderDecision, approval_status, calc_safety_stock, explain_drivers, order_quantity,
    reorder_decision,
)


def test_safety_stock_t02():
    assert calc_safety_stock(4, 5) == 14.76


@pytest.mark.parametrize("sigma, lead, z, expected", [(0, 5, 1.65, 0.0), (4, 1, 1.65, 6.6), (4, 5, 1.0, 8.94)])
def test_safety_stock_values(sigma, lead, z, expected):
    assert calc_safety_stock(sigma, lead, z) == expected


@pytest.mark.parametrize("raw, moq, pack, expected", [
    (23, 0, 6, 24),                  # T-03
    (24, 0, 6, 24), (24.0000001, 0, 6, 24), (24.01, 0, 6, 30),
    (3, 10, 6, 12),                  # moq rounded up to a whole case pack
    (-5, 0, 6, 0), (0, 12, 6, 12),
])
def test_order_quantity(raw, moq, pack, expected):
    assert order_quantity(raw, moq, pack) == expected


@pytest.mark.parametrize("value, status", [
    ("50000.00", "auto_approved"), ("50001.00", "pending"), ("0.00", "auto_approved"), ("49999.99", "auto_approved")])
def test_approval_status_t04_t05(value, status):
    assert approval_status(Decimal(value)) == status


def test_approval_status_custom_threshold():
    assert approval_status(Decimal("101"), threshold=100) == "pending"


def test_reorder_decision_example():
    d = reorder_decision(412, 4, 5, 12, 6, 45, 20, 10)
    assert d == ReorderDecision(daily_demand=7.36, safety_stock=14.76, reorder_point=51.55,
                                order_qty=402, order_value=Decimal("18090.00"), status="auto_approved")


def test_reorder_decision_pending_for_a_large_order():
    d = reorder_decision(412, 4, 5, 12, 6, 130, 20, 10)
    assert d is not None and d.order_value == Decimal("52260.00") and d.status == "pending"


def test_no_recommendation_when_stock_is_enough():
    assert reorder_decision(412, 4, 5, 12, 6, 45, 60, 10) is None
    assert reorder_decision(412, 4, 5, 12, 6, 45, 51.55, 0) is None          # exactly at the reorder point


def test_moq_drives_a_small_order():
    d = reorder_decision(2, 0, 3, 24, 6, 10, 0, 0)
    assert d is not None and d.order_qty == 24


@pytest.mark.parametrize("kwargs, message", [
    (dict(case_pack=0), "case_pack"), (dict(lead_time_days=0), "lead_time_days"),
    (dict(lead_time_days=61), "lead_time_days"), (dict(on_hand=-1), "negative"), (dict(sigma_daily=-1), "negative"),
])
def test_reorder_decision_rejects_bad_input(kwargs, message):
    args = dict(forecast_units_8w=412, sigma_daily=4, lead_time_days=5, moq=12, case_pack=6,
                unit_cost=45, on_hand=20, on_order=10)
    args.update(kwargs)
    with pytest.raises(ValueError, match=message):
        reorder_decision(**args)


def test_reorder_decision_is_a_pure_function():
    first = reorder_decision(412, 4, 5, 12, 6, 45, 20, 10)
    assert first == reorder_decision(412, 4, 5, 12, 6, 45, 20, 10)


# ---- F-08
def test_driver_is_a_value_object():
    a, b = Driver(0, 412, "Forecast"), Driver(0, 412, "Forecast")
    assert a == b and hash(a) == hash(b) and len({a, b}) == 1 and str(a) == "Forecast"
    assert Driver(1, 15, "s") < a and not a < Driver(1, 15, "s")
    assert Driver(1, 10, "later") < Driver(0, 10, "earlier")
    with pytest.raises(TypeError):
        a < 5


def test_explain_drivers_brd_example():
    assert explain_drivers(412, 14.76, 5, 20, 10, 402, 12, 6) == [
        "Forecast next 8 weeks: 412 units",
        "Safety stock for 5-day lead time: 15 units",
        "On hand and on order: 30 units"]


@pytest.mark.parametrize("args, third", [
    ((100, 10, 4, 0, 0, 114, 0, 6), "Rounded up to case pack of 6: +4 units"),
    ((2, 1, 3, 0, 0, 12, 12, 6), "Minimum order quantity applies: 12 units"),
])
def test_explain_drivers_other_third_lines(args, third):
    lines = explain_drivers(*args)
    assert len(lines) == 3 and lines[2] == third


def test_explain_drivers_singular_and_provisional():
    assert explain_drivers(2, 1, 3, 0, 0, 12, 12, 6)[1] == "Safety stock for 3-day lead time: 1 unit"
    assert explain_drivers(412, 14.76, 5, 20, 10, 402, 12, 6, provisional=True)[0].endswith(
        "(provisional, new product)")


@pytest.mark.parametrize("args", [(412, 14.76, 5, 20, 10, 402, 12, 6), (100, 10, 4, 0, 0, 114, 0, 6),
                                  (50, 0, 1, 10, 0, 42, 0, 6)])
def test_there_are_always_three_drivers(args):
    assert len(explain_drivers(*args)) == 3


def test_no_order_when_the_rounded_quantity_is_zero():
    # lead time 60 days: the reorder point (60) is above the 8-week forecast (56), so stock of 57
    # is "below the reorder point" but the forecast is already covered and nothing is needed
    assert reorder_decision(56, 0, 60, 0, 6, 10, 57, 0) is None
