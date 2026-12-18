from decimal import Decimal
from unittest.mock import patch

import pytest

from replenishment_rules.engine import generate_recommendation


@pytest.fixture
def sample_data():
    return {
        "sku_id": "P001",
        "store_id": "S001",
        "forecast_units_8w": 560,
        "sigma_daily": 4,
        "lead_time_days": 5,
        "on_hand": 20,
        "on_order": 10,
        "moq": 24,
        "case_pack": 6,
        "unit_cost": Decimal("60.00"),
        "has_valid_forecast": True
    }


@pytest.fixture
def mocked_modules():
    with (
        patch("replenishment_rules.engine.demand") as demand,
        patch("replenishment_rules.engine.inventory") as inventory,
        patch("replenishment_rules.engine.quantity") as quantity,
        patch("replenishment_rules.engine.approval") as approval
    ):
        demand.calculate_daily_demand.return_value = 10.0
        demand.calculate_safety_stock.return_value = 14.76

        inventory.calculate_inventory_position.return_value = 30
        inventory.calculate_reorder_point.return_value = 64.76
        inventory.needs_replenishment.return_value = True

        quantity.calculate_raw_quantity.return_value = 544.76
        quantity.calculate_order_quantity.return_value = 546

        approval.calculate_order_value.return_value = Decimal(
            "32760.00"
        )
        approval.determine_approval_status.return_value = (
            "auto_approved"
        )

        yield {
            "demand": demand,
            "inventory": inventory,
            "quantity": quantity,
            "approval": approval
        }


def test_generate_recommendation(sample_data, mocked_modules):
    result = generate_recommendation(**sample_data)

    assert result["sku_id"] == "P001"
    assert result["store_id"] == "S001"
    assert result["daily_demand"] == 10.0
    assert result["safety_stock"] == 14.76
    assert result["reorder_point"] == 64.76
    assert result["inventory_position"] == 30
    assert result["order_qty"] == 546
    assert result["order_value"] == Decimal("32760.00")
    assert result["status"] == "auto_approved"


def test_recommendation_drivers(sample_data, mocked_modules):
    result = generate_recommendation(**sample_data)

    assert len(result["drivers"]) == 3

    assert result["drivers"] == [
        "Forecast next 8 weeks: 560 units",
        "Safety stock for 5-day lead time: 14.76 units",
        "On hand and on order: 30 units"
    ]


def test_no_replenishment_required(sample_data, mocked_modules):
    mocked_modules["inventory"].needs_replenishment.return_value = (
        False
    )

    result = generate_recommendation(**sample_data)

    assert result is None

    mocked_modules[
        "quantity"
    ].calculate_order_quantity.assert_not_called()

    mocked_modules[
        "approval"
    ].calculate_order_value.assert_not_called()


def test_invalid_forecast_eligibility(sample_data, mocked_modules):
    sample_data["has_valid_forecast"] = False

    result = generate_recommendation(**sample_data)

    assert result is None

    mocked_modules[
        "demand"
    ].calculate_daily_demand.assert_not_called()


def test_pending_recommendation(sample_data, mocked_modules):
    sample_data["unit_cost"] = Decimal("100.00")

    mocked_modules[
        "approval"
    ].calculate_order_value.return_value = Decimal("54600.00")

    mocked_modules[
        "approval"
    ].determine_approval_status.return_value = "pending"

    result = generate_recommendation(**sample_data)

    assert result["order_value"] == Decimal("54600.00")
    assert result["status"] == "pending"


@pytest.mark.parametrize(
    "field, value",
    [
        ("sku_id", ""),
        ("store_id", ""),
        ("sku_id", "   "),
        ("store_id", "   "),
        ("has_valid_forecast", "yes")
    ]
)
def test_invalid_input(sample_data, field, value):
    sample_data[field] = value

    with pytest.raises(ValueError):
        generate_recommendation(**sample_data)


def test_dependency_function_calls(sample_data, mocked_modules):
    generate_recommendation(**sample_data)

    demand = mocked_modules["demand"]
    inventory = mocked_modules["inventory"]
    quantity = mocked_modules["quantity"]
    approval = mocked_modules["approval"]

    demand.calculate_daily_demand.assert_called_once_with(560)

    demand.calculate_safety_stock.assert_called_once_with(4, 5)

    inventory.calculate_inventory_position.assert_called_once_with(
        20, 10
    )

    inventory.calculate_reorder_point.assert_called_once_with(
        10.0, 5, 14.76
    )

    inventory.needs_replenishment.assert_called_once_with(
        30, 64.76, True
    )

    quantity.calculate_raw_quantity.assert_called_once_with(
        560, 14.76, 30
    )

    quantity.calculate_order_quantity.assert_called_once_with(
        544.76, 24, 6
    )

    approval.calculate_order_value.assert_called_once_with(
        546, Decimal("60.00")
    )

    approval.determine_approval_status.assert_called_once_with(
        Decimal("32760.00")
    )


def test_reported_calculation_precision(sample_data, mocked_modules):
    mocked_modules[
        "demand"
    ].calculate_safety_stock.return_value = 14.75804865

    mocked_modules[
        "inventory"
    ].calculate_reorder_point.return_value = 64.75804865

    result = generate_recommendation(**sample_data)

    assert result["safety_stock"] == 14.76
    assert result["reorder_point"] == 64.76

    mocked_modules[
        "quantity"
    ].calculate_raw_quantity.assert_called_once_with(
        560, 14.75804865, 30
    )
