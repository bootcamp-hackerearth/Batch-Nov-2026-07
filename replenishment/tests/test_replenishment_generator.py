from decimal import Decimal

import pytest

from app.replenish.generator import (
    calculate_recommendation
)


def calculate(**overrides):
    values = {
        "weekly_demand": 350,
        "sigma_daily": 10,
        "lead_time": 7,
        "on_hand": 100,
        "on_order": 50,
        "case_pack": 12,
        "moq": 24,
        "unit_cost": 65
    }

    values.update(overrides)

    return calculate_recommendation(**values)


def test_daily_demand():
    assert calculate()["daily_demand"] == 50


def test_safety_stock():
    assert calculate()["safety_stock"] == (
        pytest.approx(43.65)
    )


def test_reorder_point():
    assert calculate()["reorder_point"] == (
        pytest.approx(393.65)
    )


def test_inventory_position():
    assert calculate()["inventory_position"] == 150


def test_order_quantity():
    assert calculate()["order_qty"] == 2700


def test_order_value():
    assert calculate()["order_value"] == (
        Decimal("175500.00")
    )


def test_sufficient_inventory():
    result = calculate(on_hand=1000)

    assert result["order_qty"] == 0
    assert result["status"] == "not_required"


def test_minimum_order_quantity():
    result = calculate(
        weekly_demand=1,
        sigma_daily=0,
        on_hand=0,
        on_order=0,
        moq=25
    )

    assert result["order_qty"] == 36


def test_automatic_approval():
    assert calculate(unit_cost=10)["status"] == "auto_approved"


def test_pending_approval():
    result = calculate(unit_cost=1000)

    assert result["status"] == "pending"


def test_exact_approval_threshold():
    result = calculate(
        weekly_demand=12.5,
        sigma_daily=0,
        lead_time=1,
        on_hand=0,
        on_order=0,
        case_pack=10,
        moq=10,
        unit_cost=500
    )

    assert result["order_value"] == Decimal("50000.00")
    assert result["status"] == "auto_approved"


def test_reorder_point_boundary():
    result = calculate(
        weekly_demand=350,
        sigma_daily=0,
        on_hand=350,
        on_order=0
    )
    assert result["order_qty"] == 0
