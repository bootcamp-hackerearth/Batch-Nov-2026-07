"""F-06 for many SKU-stores: forecast totals, sigma and the planner."""
import logging
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.domain.sku import SKU
from app.replenish.planner import PlannedOrder, ReplenishmentPlanner, forecast_totals

ORIGIN = date(2026, 12, 7)


@pytest.fixture
def planner():
    daily = {("S1", "ST1", ORIGIN - timedelta(days=k)): 8 for k in range(1, 29)}   # 28 days of 8, 28 days of 0
    sku = SKU("S1", "Beverages", 6, 12, 5, "45")
    return ReplenishmentPlanner({"S1": sku}, {("S1", "ST1"): (20, 10)}, daily, ORIGIN)


def test_forecast_totals_adds_the_weeks():
    forecasts = {("S1", "ST1", date(2026, 12, 7)): (10.0, "baseline"), ("S1", "ST1", date(2026, 12, 14)): (5.5, "baseline"),
                 ("S2", "ST1", date(2026, 12, 7)): (1.0, "baseline")}
    assert forecast_totals(forecasts) == {("S1", "ST1"): 15.5, ("S2", "ST1"): 1.0}


def test_sigma_daily_by_hand(planner):
    assert planner.sigma_daily("S1", "ST1") == 4.0               # mean 4, every day is 4 away
    assert planner.sigma_daily("S1", "ST9") == 0.0


def test_plan_end_to_end(planner):
    [order] = planner.plan({("S1", "ST1"): 412})
    assert isinstance(order, PlannedOrder) and order.sigma_daily == 4.0
    d = order.decision
    assert (d.safety_stock, d.reorder_point, d.order_qty) == (14.76, 51.55, 402)
    assert d.order_value == Decimal("18090.00") and d.status == "auto_approved"
    assert order.drivers == ("Forecast next 8 weeks: 412 units", "Safety stock for 5-day lead time: 15 units",
                             "On hand and on order: 30 units")


def test_provisional_wording(planner):
    [order] = planner.plan({("S1", "ST1"): 412}, provisional={("S1", "ST1")})
    assert order.drivers[0].endswith("(provisional, new product)")


def test_no_order_when_stock_is_enough_or_no_forecast(planner):
    assert planner.plan({("S1", "ST1"): 100}) == []
    assert planner.plan({}) == []                                # R-08: no forecast row, no recommendation


def test_missing_data_is_skipped_and_reported(planner, caplog):
    with caplog.at_level(logging.WARNING, logger="app.replenish.planner"):
        assert planner.plan({("S1", "ST2"): 412, ("S9", "ST1"): 412}) == []
    assert planner.skipped == ["S1/ST2: no inventory record", "S9/ST1: unknown SKU"]
    assert "skipped S1/ST2" in caplog.text
    planner.plan({})
    assert planner.skipped == []                                 # reset on every run
