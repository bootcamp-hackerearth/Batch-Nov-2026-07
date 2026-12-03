import pytest

from models import Product, ReplenishmentOrder


@pytest.fixture
def sample_product():

    return Product(
        "P001",
        "Rice",
        "Grocery",
        60.0,
        20,
        3,
        10,
        [10, 12, 8, 15, 10, 14, 15]
    )


def test_product_stock(sample_product):

    assert sample_product.get_stock() == 20


def test_update_stock(sample_product):

    sample_product.update_stock(50)

    assert sample_product.get_stock() == 50


def test_negative_stock(sample_product):

    sample_product.update_stock(-10)

    assert sample_product.get_stock() == 20


def test_order_creation(sample_product):

    order = ReplenishmentOrder(
        "ORD001", sample_product, 25
    )

    assert order.get_status() == "Pending"
    assert order.calculate_value() == 1500.0


def test_order_approval(sample_product):

    order = ReplenishmentOrder(
        "ORD001", sample_product, 25
    )

    order.approve()

    assert order.get_status() == "Approved"


def test_order_rejection(sample_product):

    order = ReplenishmentOrder(
        "ORD001", sample_product, 25
    )

    order.reject()

    assert order.get_status() == "Rejected"


def test_reviewed_order(sample_product):

    order = ReplenishmentOrder(
        "ORD001", sample_product, 25
    )

    order.approve()
    order.reject()

    assert order.get_status() == "Approved"