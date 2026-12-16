from app.replenish.rules import (
    calculate_order_quantity,
    determine_approval_status
)

from app.accuracy.wape import calculate_wape


def test_t03_case_pack_rounding():
    result = calculate_order_quantity(
        raw_order=23,
        case_pack=6,
        moq=0
    )

    assert result == 24


def test_t04_approval_threshold_boundary():
    result = determine_approval_status(50000.00)

    assert result == "auto_approved"


def test_t05_above_approval_threshold():
    result = determine_approval_status(50001.00)

    assert result == "pending"


def test_t06_wape_calculation():
    actuals = [10, 12]
    forecasts = [9, 15]

    result = calculate_wape(actuals, forecasts)

    assert round(result, 1) == 18.2