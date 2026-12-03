
import csv

from app.entities import Product
from app.exceptions import ProductNotFoundError
from app.entities import StandardProduct
PRODUCT_FILE = "data/products.csv"


def load_products():
    products = []

    with open(PRODUCT_FILE, "r", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            product = StandardProduct(
                row["product_id"],
                row["product_name"],
                row["category"],
                row["price"]
            )

            products.append(product)

    return products


def display_products():
    products = load_products()

    print("\n========== PRODUCT LIST ==========")

    for product in products:
        product.display_details()



def search_product(product_id):
    products = load_products()

    for product in products:
        if product.product_id.lower() == product_id.lower():
            print("\nProduct Found!")
            product.display_details()
            return

    raise ProductNotFoundError(
        f"Product ID {product_id} was not found."
    )
