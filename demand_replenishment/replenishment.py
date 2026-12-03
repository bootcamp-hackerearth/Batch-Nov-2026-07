from math import ceil

from data import products, create_product_object
from forecast import BasicForecast, AdjustedForecast
from forecast import select_demand_factor
from models import ReplenishmentOrder
from utils import show_heading


# Store replenishment orders
orders = []


# Calculate stock required during supplier lead time
def calculate_required_stock(
    demand: float, lead_time: int
) -> int:

    return ceil(demand * lead_time)


# Identify inventory status
def get_inventory_status(
    stock: int, required_stock: int
) -> str:

    if stock < required_stock:
        return "Low Stock"

    elif stock > required_stock * 2:
        return "Excess Stock"

    else:
        return "Sufficient Stock"


# Calculate recommended order quantity
def calculate_order_quantity(
    stock: int, required_stock: int, moq: int
) -> int:

    shortage = required_stock - stock

    if shortage <= 0:
        return 0

    return max(shortage, moq)


# Generator to identify low-stock products
def low_stock_products():
    for product_id in products:
        product = create_product_object(product_id)

        forecast = BasicForecast(product.sales)
        demand = forecast.predict()

        required = calculate_required_stock(
            demand, product.lead_time
        )

        if product.get_stock() < required:
            yield product


# Display inventory status for all products
@show_heading("INVENTORY STATUS")
def display_inventory_status():
    print("Based on regular daily sales\n")

    print(
        f"{'ID':<8}"
        f"{'Product':<12}"
        f"{'Stock':<10}"
        f"{'Required':<12}"
        f"{'Status':<20}"
    )

    print("-" * 65)

    for product_id in products:
        product = create_product_object(product_id)

        forecast = BasicForecast(product.sales)
        demand = forecast.predict()

        required = calculate_required_stock(
            demand, product.lead_time
        )

        stock = product.get_stock()

        status = get_inventory_status(stock, required)

        print(
            f"{product.product_id:<8}"
            f"{product.name:<12}"
            f"{stock:<10}"
            f"{required:<12}"
            f"{status:<20}"
        )


# Display low-stock products using generator
@show_heading("PRODUCTS REQUIRING ATTENTION")
def display_low_stock():
    found = False

    for product in low_stock_products():
        print(
            f"{product.product_id} - "
            f"{product.name} | "
            f"Available stock: {product.get_stock()} units"
        )

        found = True

    if not found:
        print("All products have sufficient stock.")


# Select a product object
def select_inventory_product():
    print("\nAVAILABLE PRODUCTS")
    print("-" * 30)

    for product_id, details in products.items():
        print(f"{product_id} - {details['name']}")

    print("-" * 30)

    product_id = input("Enter product ID: ")

    product = create_product_object(product_id)

    if product is None:
        print("Product not found.")

    return product


# Generate replenishment recommendation
@show_heading("REPLENISHMENT RECOMMENDATION")
def recommend_replenishment():
    product = select_inventory_product()

    if product is None:
        return

    selection = select_demand_factor()

    if selection is None:
        return

    description, factor = selection

    if factor == 0:
        forecast = BasicForecast(product.sales)
    else:
        forecast = AdjustedForecast(
            product.sales, factor
        )

    demand = forecast.predict()
    stock = product.get_stock()

    required = calculate_required_stock(
        demand, product.lead_time
    )

    shortage = max(0, required - stock)

    quantity = calculate_order_quantity(
        stock, required, product.moq
    )

    status = get_inventory_status(stock, required)

    print("\nREPLENISHMENT RESULT")
    print("-" * 50)

    print(f"Product: {product.name}")
    print(f"Sales condition: {description}")
    print(f"Daily demand: {demand:.2f} units")
    print(f"Current stock: {stock} units")
    print(f"Supplier lead time: {product.lead_time} days")
    print(f"Required stock: {required} units")
    print(f"Inventory status: {status}")
    print(f"Stock shortage: {shortage} units")
    print(f"Minimum order quantity: {product.moq} units")
    print(f"Recommended order: {quantity} units")
    print(f"Estimated order cost: Rs. {quantity * product.price:.2f}")

    print("-" * 50)

    if quantity == 0:
        print("No replenishment required.")
        return

    print("\n1. Create replenishment order")
    print("2. Return to main menu")

    choice = input("Enter your choice: ").strip()

    if choice == "1":
        order_id = f"ORD{len(orders) + 1:03d}"

        order = ReplenishmentOrder(
            order_id, product, quantity
        )

        orders.append(order)

        print("\nOrder created successfully!")
        print(order)
        print("The order is waiting for approval.")

    elif choice == "2":
        print("Returning to main menu.")

    else:
        print("Invalid choice. Order was not created.")