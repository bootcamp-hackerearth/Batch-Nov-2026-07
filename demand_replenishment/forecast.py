from data import get_product, adjustment_factors
from utils import show_heading


# Calculate average daily demand
def calculate_average(sales):
    if len(sales) == 0:
        return 0.0

    return sum(sales) / len(sales)


# Closure for demand adjustment
def create_adjustment(factor):
    def adjust(demand):
        return demand + (demand * factor)

    return adjust


# Display demand calculation
@show_heading("DEMAND CALCULATION")
def display_demand():
    product_id = input("Enter product ID: ")
    product = get_product(product_id)

    if product is None:
        print("Product not found.")
        return

    average = calculate_average(product["sales"])

    print(f"\nProduct: {product['name']}")
    print(f"Average daily demand: {average:.2f} units")

    print("\nAvailable demand factors:")

    for name, factor in adjustment_factors.items():
        print(f"{name}: {factor * 100:.0f}%")

    selected = input("\nEnter demand factor: ")
    selected = selected.strip().lower()

    if selected not in adjustment_factors:
        print("Invalid demand factor.")
        return

    factor = adjustment_factors[selected]

    adjust = create_adjustment(factor)
    adjusted_demand = adjust(average)

    print("\nDEMAND RESULT")
    print(f"Product: {product['name']}")
    print(f"Base demand: {average:.2f} units/day")
    print(f"Selected factor: {selected}")
    print(f"Adjustment: {factor * 100:.0f}%")
    print(f"Adjusted demand: {adjusted_demand:.2f} units/day")