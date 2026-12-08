import pytest
from app.reorder_decision import calculate_reorder_decision


def test_no_reorder_when_stock_position_is_sufficient():
    result = calculate_reorder_decision(
        forecast_units_8w=560,
        sigma_daily=0,
        lead_time_days=5,
        moq=0,
        case_pack=1,
        unit_cost=10,
        on_hand=40,
        on_order=10
    )

    assert result is None


def test_reorder_quantity_uses_case_pack_and_moq():
    result = calculate_reorder_decision(
        forecast_units_8w=560,
        sigma_daily=10,
        lead_time_days=5,
        moq=12,
        case_pack=6,
        unit_cost=100,
        on_hand=20,
        on_order=0
    )
    assert result["order_qty"] == 582
    assert result["order_value"] == 58200
    assert result["status"] == "pending"
    

def test_order_value_of_50000_is_auto_approved():
    result = calculate_reorder_decision(
        forecast_units_8w=500,
        sigma_daily=0,
        lead_time_days=5,
        moq=0,
        case_pack=1,
        unit_cost=100,
        on_hand=0,
        on_order=0
    )

    assert result["order_qty"] == 500
    assert result["order_value"] == 50000
    assert result["status"] == "auto_approved"


def test_order_value_above_50000_is_pending():
    result = calculate_reorder_decision(
        forecast_units_8w=560,
        sigma_daily=0,
        lead_time_days=5,
        moq=0,
        case_pack=1,
        unit_cost=100,
        on_hand=0,
        on_order=0
    )

    # This input produces ₹56,000, not ₹50,000.
    # Adjust the forecast to 560 only if using this test's
    # expected quantity of 560.
    assert result["order_value"] == 56000
    assert result["status"] == "pending"


def test_minimum_order_quantity_is_respected():
    result = calculate_reorder_decision(
        forecast_units_8w=100,
        sigma_daily=0,
        lead_time_days=5,
        moq=30,
        case_pack=10,
        unit_cost=10,
        on_hand=0,
        on_order=0
    )

    assert result["order_qty"] == 100
    assert result["order_value"] == 1000
    assert result["status"] == "auto_approved"


def test_moq_increases_order_quantity():
    result = calculate_reorder_decision(
        forecast_units_8w=20,
        sigma_daily=0,
        lead_time_days=5,
        moq=30,
        case_pack=10,
        unit_cost=10,
        on_hand=0,
        on_order=0
    )

    assert result["order_qty"] == 30
    assert result["order_value"] == 300
    assert result["status"] == "auto_approved"

def test_invalid_case_pack_raises_error():
    with pytest.raises(ValueError):
        calculate_reorder_decision(
            forecast_units_8w=100,
            sigma_daily=5,
            lead_time_days=5,
            moq=10,
            case_pack=0,
            unit_cost=10,
            on_hand=20,
            on_order=0
        )


def test_invalid_lead_time_raises_error():
    with pytest.raises(ValueError):
        calculate_reorder_decision(
            forecast_units_8w=100,
            sigma_daily=5,
            lead_time_days=0,
            moq=10,
            case_pack=10,
            unit_cost=10,
            on_hand=20,
            on_order=0
        )


def test_negative_forecast_raises_error():
    with pytest.raises(ValueError):
        calculate_reorder_decision(
            forecast_units_8w=-10,
            sigma_daily=5,
            lead_time_days=5,
            moq=10,
            case_pack=10,
            unit_cost=10,
            on_hand=20,
            on_order=0
        )


def test_negative_sigma_daily_raises_error():
    with pytest.raises(ValueError):
        calculate_reorder_decision(
            forecast_units_8w=100,
            sigma_daily=-5,
            lead_time_days=5,
            moq=10,
            case_pack=10,
            unit_cost=10,
            on_hand=20,
            on_order=0
        )


def test_negative_moq_raises_error():
    with pytest.raises(ValueError):
        calculate_reorder_decision(
            forecast_units_8w=100,
            sigma_daily=5,
            lead_time_days=5,
            moq=-10,
            case_pack=10,
            unit_cost=10,
            on_hand=20,
            on_order=0
        )

def test_negative_on_hand_raises_error():
    with pytest.raises(ValueError):
        calculate_reorder_decision(
            forecast_units_8w=100,
            sigma_daily=5,
            lead_time_days=5,
            moq=10,
            case_pack=10,
            unit_cost=10,
            on_hand=-5,
            on_order=0
        )


def test_negative_on_order_raises_error():
    with pytest.raises(ValueError):
        calculate_reorder_decision(
            forecast_units_8w=100,
            sigma_daily=5,
            lead_time_days=5,
            moq=10,
            case_pack=10,
            unit_cost=10,
            on_hand=20,
            on_order=-5
        )


def test_negative_unit_cost_raises_error():
    with pytest.raises(ValueError):
        calculate_reorder_decision(
            forecast_units_8w=100,
            sigma_daily=5,
            lead_time_days=5,
            moq=10,
            case_pack=10,
            unit_cost=-10,
            on_hand=20,
            on_order=0
        )
