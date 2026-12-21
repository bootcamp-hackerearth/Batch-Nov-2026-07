import pytest
from app.replenish.rules import (
    calculate_safety_stock,
    calculate_reorder_point,
    calculate_inventory_position,
    round_to_case_pack,
    calculate_order_quantity,
    calculate_order_value,
)


def test_negative_units_rejected():
    with pytest.raises(ValueError):
        calculate_safety_stock([10, -1, 12], 5, 1.65)


def test_safety_stock_calculation():
    result = calculate_safety_stock([10, 10, 10], 4, 1.65)
    assert result == 0


def test_case_pack_rounding():
    assert round_to_case_pack(11, 6, 1) == 12
    assert round_to_case_pack(2, 6, 8) == 12


def test_zero_order_stays_zero():
    assert round_to_case_pack(0, 6, 8) == 0


def test_reorder_point():
    assert calculate_reorder_point(10, 5, 20) == 70


def test_inventory_position():
    assert calculate_inventory_position(50, 20, 5) == 65


def test_order_quantity():
    assert calculate_order_quantity(100, 80, 12, 6) == 24


def test_order_value():
    assert calculate_order_value(24, 12.5) == 300
