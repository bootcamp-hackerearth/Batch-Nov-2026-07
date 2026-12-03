import pytest

from app.exceptions import check_product, ProductNotFoundError
from app.products import Product


def test_product_found():
    products = [
        Product("P001", "Rice", "Groceries", 60)
    ]

    result = check_product("P001", products)

    assert result.product_name == "Rice"


def test_product_not_found():
    products = []

    with pytest.raises(ProductNotFoundError):
        check_product("P999", products)