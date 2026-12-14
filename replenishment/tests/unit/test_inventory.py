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