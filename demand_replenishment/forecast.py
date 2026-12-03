from data import select_product, adjustment_factors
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
    product = select_product()

    if product is None:
        return

    average = calculate_average(product["sales"])

    print(f"\nProduct: {product['name']}")
    print(f"Total historical sales: {sum(product['sales'])} units")
    print(f"Number of days: {len(product['sales'])}")
    print(f"Average daily demand: {average:.2f} units")

    # User-friendly demand options
    options = {
        "1": ("normal", "Regular sales (No change)"),
        "2": ("promotion", "Discounts and special offers"),
        "3": ("hot_weather", "Hot weather conditions"),
        "4": ("local_event", "Nearby events and celebrations"),
        "5": ("seasonal", "Festival and seasonal sales")
    }

    print("\nSELECT EXPECTED SALES CONDITION")
    print("-" * 55)

    for number, option in options.items():
        key, description = option
        percentage = adjustment_factors[key] * 100

        print(f"{number}. {description:<38} {percentage:.0f}%")

    print("-" * 55)

    choice = input("\nEnter your choice (1-5): ").strip()

    if choice not in options:
        print("Invalid choice. Please select between 1 and 5.")
        return

    key, description = options[choice]
    factor = adjustment_factors[key]

    adjust = create_adjustment(factor)
    adjusted_demand = adjust(average)
    additional_demand = adjusted_demand - average

    print("\nDEMAND RESULT")
    print("-" * 45)
    print(f"Product: {product['name']}")
    print(f"Base demand: {average:.2f} units/day")
    print(f"Selected condition: {description}")
    print(f"Adjustment: {factor * 100:.0f}%")
    print(f"Additional demand: {additional_demand:.2f} units/day")
    print(f"Adjusted demand: {adjusted_demand:.2f} units/day")
    print(f"Estimated weekly demand: {adjusted_demand * 7:.2f} units")
    print("-" * 45)