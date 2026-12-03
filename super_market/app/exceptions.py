
class ProductNotFoundError(Exception):
    pass


def check_product(product_id, products):
    for product in products:
        if product.product_id == product_id:
            return product

    raise ProductNotFoundError(
        f"Product {product_id} not found"
    )


def safe_check_product(product_id, products):
    try:
        return check_product(product_id, products)

    except ProductNotFoundError as error:
        print("Error:", error)
        return None

    finally:
        print("Product search completed")
