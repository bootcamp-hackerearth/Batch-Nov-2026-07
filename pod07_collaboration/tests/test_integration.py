from decimal import Decimal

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


def test_automatic_approval(sample_data):
    result = generate_recommendation(**sample_data)

    assert result is not None
    assert result["daily_demand"] == 10.0
    assert result["safety_stock"] == 14.76
    assert result["inventory_position"] == 30
    assert result["reorder_point"] == 64.76
    assert result["order_qty"] == 546
    assert result["order_value"] == Decimal("32760.00")
    assert result["status"] == "auto_approved"


def test_pending_approval(sample_data):
    sample_data["unit_cost"] = Decimal("100.00")

    result = generate_recommendation(**sample_data)

    assert result is not None
    assert result["order_qty"] == 546
    assert result["order_value"] == Decimal("54600.00")
    assert result["status"] == "pending"


def test_sufficient_inventory(sample_data):
    sample_data["on_hand"] = 100

    result = generate_recommendation(**sample_data)

    assert result is None


def test_invalid_forecast(sample_data):
    sample_data["has_valid_forecast"] = False

    result = generate_recommendation(**sample_data)

    assert result is None