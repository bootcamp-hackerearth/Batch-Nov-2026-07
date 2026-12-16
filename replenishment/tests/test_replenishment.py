
import pytest

from app.services import calculate_replenishment, calculate_wape


# T-03: Case pack rounding
def test_case_pack_rounding():
    result = calculate_replenishment(
        forecast_units_8w=23,
        sigma_daily=0,
        lead_time_days=1,
        moq=0,
        case_pack=6,
        unit_cost=1,
        on_hand=0,
        on_order=0
    )

    assert result["order_qty"] == 24


# T-04: Approval threshold boundary
def test_approval_threshold_boundary():
    result = calculate_replenishment(
        forecast_units_8w=50000,
        sigma_daily=0,
        lead_time_days=1,
        moq=0,
        case_pack=1,
        unit_cost=1,
        on_hand=0,
        on_order=0
    )

    assert result["order_value"] == 50000
    assert result["status"] == "auto_approved"


# T-05: Approval threshold above boundary
def test_approval_threshold_above():
    result = calculate_replenishment(
        forecast_units_8w=50001,
        sigma_daily=0,
        lead_time_days=1,
        moq=0,
        case_pack=1,
        unit_cost=1,
        on_hand=0,
        on_order=0
    )

    assert result["order_value"] == 50001
    assert result["status"] == "pending"


# T-06: WAPE calculation
def test_wape_calculation():
    result = calculate_wape(
        actuals=[10, 12],
        forecasts=[9, 15]
    )

    assert result == 18.2


# Additional validation tests
def test_wape_rejects_different_lengths():
    with pytest.raises(ValueError):
        calculate_wape(
            actuals=[10, 12],
            forecasts=[9]
        )


def test_wape_rejects_empty_actuals():
    with pytest.raises(ValueError):
        calculate_wape(
            actuals=[],
            forecasts=[]
        )


def test_wape_rejects_zero_total_actuals():
    with pytest.raises(ValueError):
        calculate_wape(
            actuals=[0, 0],
            forecasts=[1, 2]
        )


def test_invalid_case_pack():
    with pytest.raises(ValueError):
        calculate_replenishment(
            forecast_units_8w=100,
            sigma_daily=2,
            lead_time_days=5,
            moq=0,
            case_pack=0,
            unit_cost=10,
            on_hand=0,
            on_order=0
        )


def test_invalid_lead_time():
    with pytest.raises(ValueError):
        calculate_replenishment(
            forecast_units_8w=100,
            sigma_daily=2,
            lead_time_days=61,
            moq=0,
            case_pack=1,
            unit_cost=10,
            on_hand=0,
            on_order=0
        )

# T-02: Safety stock calculation
def test_safety_stock_calculation():
    result = calculate_replenishment(
        forecast_units_8w=100,
        sigma_daily=2,
        lead_time_days=4,
        moq=0,
        case_pack=1,
        unit_cost=10,
        on_hand=0,
        on_order=0
    )

    assert result["safety_stock"] == 6.6
