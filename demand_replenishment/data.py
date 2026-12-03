from models import Product

# Sample product data for demand forecasting

products = {
    "P001": {
        "name": "Rice",
        "category": "Grocery",
        "price": 60.0,
        "stock": 20,
        "lead_time": 3,
        "moq": 10,
        "sales": [10, 12, 8, 15, 10, 14, 15]
    },
    "P002": {
        "name": "Milk",
        "category": "Dairy",
        "price": 30.0,
        "stock": 15,
        "lead_time": 2,
        "moq": 10,
        "sales": [15, 18, 20, 16, 19, 17, 21]
    },
    "P003": {
        "name": "Biscuits",
        "category": "Snacks",
        "price": 20.0,
        "stock": 100,
        "lead_time": 4,
        "moq": 20,
        "sales": [5, 8, 6, 7, 5, 4, 7]
    },
    "P004": {
        "name": "Sugar",
        "category": "Grocery",
        "price": 45.0,
        "stock": 30,
        "lead_time": 3,
        "moq": 10,
        "sales": [8, 10, 9, 12, 11, 10, 10]
    },
    "P005": {
        "name": "Chips",
        "category": "Snacks",
        "price": 25.0,
        "stock": 25,
        "lead_time": 2,
        "moq": 15,
        "sales": [12, 15, 18, 14, 16, 20, 17]
    }
}

# Days of the week stored as a tuple
days = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

# Demand adjustment factors
adjustment_factors = {
    "normal": 0.0,
    "promotion": 0.25,
    "hot_weather": 0.15,
    "local_event": 0.20,
    "seasonal": 0.10
}

# Unique product categories using set comprehension
categories = {
    product["category"]
    for product in products.values()
}


def display_products():
    print("\nPRODUCT DETAILS")
    print("-" * 65)

    print(f"{'ID':<8}{'Name':<12}{'Category':<12}"
          f"{'Price':<10}{'Stock':<10}")

    print("-" * 65)

    for product_id, product in products.items():
        print(
            f"{product_id:<8}"
            f"{product['name']:<12}"
            f"{product['category']:<12}"
            f"{product['price']:<10.2f}"
            f"{product['stock']:<10}"
        )


def display_sales():
    print("\nWEEKLY SALES HISTORY")
    print("-" * 65)

    for product_id, product in products.items():
        print(f"\n{product_id} - {product['name']}")

        for day, units in zip(days, product["sales"]):
            print(f"{day}: {units} units")

        total = sum(product["sales"])
        print(f"Total sales: {total} units")


def display_categories():
    print("\nPRODUCT CATEGORIES")

    for category in sorted(categories):
        print(category)


def get_product(product_id):
    product_id = product_id.strip().upper()
    return products.get(product_id)


def select_product():
    print("\nAVAILABLE PRODUCTS")
    print("-" * 30)

    for product_id, product in products.items():
        print(f"{product_id} - {product['name']}")

    print("-" * 30)

    product_id = input("Enter product ID: ")
    product = get_product(product_id)

    if product is None:
        print("Product not found.")

    return product

def create_product_object(product_id):
    product_id = product_id.strip().upper()
    product = get_product(product_id)

    if product is None:
        return None

    return Product(
        product_id,
        product["name"],
        product["category"],
        product["price"],
        product["stock"],
        product["lead_time"],
        product["moq"],
        product["sales"]
    )