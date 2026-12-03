import pytest

from app.products import search_product
from app.exceptions import ProductNotFoundError


def test_product_not_found():
    with pytest.raises(ProductNotFoundError):
        search_product("P999")