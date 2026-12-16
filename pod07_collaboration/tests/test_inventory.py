
import pytest

from pod07_collaboration.replenishment_rules.inventory import (
    calculate_inventory_position,
    calculate_reorder_point,
    needs_replenishment,
)


def test_calculate_inventory_position():
    assert calculate_inventory_position(20, 10) == 30


def test_calculate_reorder_point():
    assert calculate_reorder_point(10, 5, 14.76) == pytest.approx(64.76)


def test_needs_replenishment_below_reorder_point():
    assert needs_replenishment(30, 64.76) is True


def test_no_replenishment_at_reorder_point():
    assert needs_replenishment(50, 50) is False


def test_no_replenishment_without_valid_forecast():
    assert needs_replenishment(30, 64.76, False) is False


def test_no_replenishment_for_discontinued_sku():
    assert needs_replenishment(10, 50, is_discontinued=True) is False


def test_active_sku_can_be_replenished():
    assert needs_replenishment(10, 50, is_discontinued=False) is True


def test_no_replenishment_for_discontinued_sku_with_invalid_forecast():
    assert needs_replenishment(
        10, 50, has_valid_forecast=False, is_discontinued=True
    ) is False


@pytest.mark.parametrize(
    "on_hand, on_order",
    [(-1, 10), (10, -1), (1.5, 2), (True, 2)],
)
def test_invalid_inventory_position_inputs(on_hand, on_order):
    with pytest.raises(ValueError):
        calculate_inventory_position(on_hand, on_order)


@pytest.mark.parametrize(
    "daily_demand, lead_time, safety_stock",
    [
        (-1, 5, 10),
        (10, 0, 10),
        (10, 61, 10),
        (10, 5, -1),
        (float("nan"), 5, 10),
        (float("inf"), 5, 10),
    ],
)
def test_invalid_reorder_point_inputs(daily_demand, lead_time, safety_stock):
    with pytest.raises(ValueError):
        calculate_reorder_point(daily_demand, lead_time, safety_stock)


@pytest.mark.parametrize(
    "inventory_position, reorder_point, forecast",
    [
        (-1, 50, True),
        (10, -1, True),
        (10, float("nan"), True),
        (10, float("inf"), True),
        (10, 50, "yes"),
    ],
)
def test_invalid_replenishment_inputs(inventory_position, reorder_point, forecast):
    with pytest.raises(ValueError):
        needs_replenishment(inventory_position, reorder_point, forecast)


def test_invalid_discontinued_flag():
    with pytest.raises(ValueError):
        needs_replenishment(10, 50, is_discontinued="yes")
