
import pytest

from pod07_collaboration.replenishment_rules.quantity import (
    calculate_raw_quantity,
    calculate_order_quantity,
)


# Tests for raw order quantity calculation

def test_calculate_raw_quantity():
    result = calculate_raw_quantity(
        forecast_units_8w=40,
        safety_stock=10,
        inventory_position=20,
    )

    assert result == 30


def test_calculate_raw_quantity_when_inventory_exceeds_requirement():
    result = calculate_raw_quantity(
        forecast_units_8w=20,
        safety_stock=5,
        inventory_position=30,
    )

    assert result == -5


# Tests for MOQ and case pack rounding

def test_case_pack_rounding_acceptance_t03():
    """T-03: Raw quantity 23, case pack 6 should produce 24."""
    result = calculate_order_quantity(
        raw_quantity=23,
        moq=0,
        case_pack=6,
    )

    assert result == 24


def test_order_quantity_rounds_up_to_next_case_pack():
    result = calculate_order_quantity(
        raw_quantity=25,
        moq=0,
        case_pack=6,
    )

    assert result == 30


def test_moq_is_applied_before_case_pack_rounding():
    result = calculate_order_quantity(
        raw_quantity=10,
        moq=25,
        case_pack=6,
    )

    assert result == 30


def test_quantity_already_divisible_by_case_pack():
    result = calculate_order_quantity(
        raw_quantity=24,
        moq=0,
        case_pack=6,
    )

    assert result == 24


def test_moq_already_divisible_by_case_pack():
    result = calculate_order_quantity(
        raw_quantity=10,
        moq=24,
        case_pack=6,
    )

    assert result == 24


def test_zero_quantity_with_zero_moq():
    result = calculate_order_quantity(
        raw_quantity=0,
        moq=0,
        case_pack=6,
    )

    assert result == 0


def test_fractional_raw_quantity_rounds_up():
    result = calculate_order_quantity(
        raw_quantity=23.5,
        moq=0,
        case_pack=6,
    )

    assert result == 24
