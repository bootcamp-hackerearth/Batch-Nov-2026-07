import pytest

from replenishment import (
    calculate_required_stock,
    calculate_order_quantity,
    get_inventory_status,
    low_stock_products
)


@pytest.mark.parametrize(
    "demand, lead_time, expected",
    [
        (15, 3, 45),
        (13.8, 3, 42),
        (12, 3, 36),
        (0, 3, 0)
    ]
)
def test_required_stock(demand, lead_time, expected):

    assert calculate_required_stock(
        demand, lead_time
    ) == expected


@pytest.mark.parametrize(
    "stock, required, moq, expected",
    [
        (20, 45, 10, 25),
        (40, 45, 10, 10),
        (50, 45, 10, 0),
        (30, 30, 10, 0)
    ]
)
def test_order_quantity(stock, required, moq, expected):

    assert calculate_order_quantity(
        stock, required, moq
    ) == expected


@pytest.mark.parametrize(
    "stock, required, expected",
    [
        (20, 45, "Low Stock"),
        (45, 45, "Sufficient Stock"),
        (100, 24, "Excess Stock")
    ]
)
def test_inventory_status(stock, required, expected):

    assert get_inventory_status(
        stock, required
    ) == expected


def test_low_stock_generator():

    product_ids = [
        product.product_id
        for product in low_stock_products()
    ]

    assert product_ids == ["P001", "P002", "P005"]