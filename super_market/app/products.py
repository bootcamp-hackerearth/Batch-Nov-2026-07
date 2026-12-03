import csv


class Product:
    def __init__(self, product_id, product_name, category, unit_price):
        self.product_id = product_id
        self.product_name = product_name
        self.category = category
        self.unit_price = float(unit_price)

    def __str__(self):
        return f"{self.product_id} - {self.product_name} - Rs.{self.unit_price}"


def load_products():
    products = []

    with open("data/products.csv", "r") as file:
        reader = csv.DictReader(file)

        for row in reader:
            product = Product(
                row["product_id"],
                row["product_name"],
                row["category"],
                row["unit_price"]
            )
            products.append(product)

    return products
