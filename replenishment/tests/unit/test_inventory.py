from app.services.inventory import calculate_replenishment


def test_replenishment_required():

    result = calculate_replenishment(
        560, 5, 7, 20, 10, 12, 6
    )

    assert result is not None
    assert result["daily_demand"] == 10.0
    assert result["order_qty"] == 552


def test_replenishment_not_required():

    result = calculate_replenishment(
        560, 5, 7, 200, 100, 12, 6
    )

    assert result is None


def test_case_pack_rounding():

    result = calculate_replenishment(
        560, 5, 7, 20, 10, 12, 6
    )

    assert result["order_qty"] % 12 == 0
    

import pytest

from app.services.inventory import calculate_order_quantity


def test_moq_with_case_pack_rounding():
    assert calculate_order_quantity(23, 6, 25) == 30


def test_zero_order_quantity():
    assert calculate_order_quantity(0, 6, 25) == 0


def test_invalid_case_pack():
    with pytest.raises(ValueError):
        calculate_order_quantity(23, 0)


def test_negative_order_quantity():
    with pytest.raises(ValueError):
        calculate_order_quantity(-10, 6)


def test_invalid_forecast_quantity():
    with pytest.raises(ValueError):
        calculate_replenishment(-560, 5, 7, 20, 10, 12, 6)
