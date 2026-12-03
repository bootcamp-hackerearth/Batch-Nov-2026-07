from app.forecasting import calculate_average_demand
from app.closures import create_demand_adjuster


def calculate_adjusted_demand():

    forecast = calculate_average_demand()

    print("\n========== PROMOTION / EVENT ADJUSTMENT ==========")

    product_id = input("Enter Product ID: ")

    if product_id not in forecast:
        print("Product not found in sales history.")
        return

    print("1. Promotion")
    print("2. Local Event")
    print("3. Weather Impact")

    choice = input("Select adjustment type: ")

    if choice == "1":
        percentage = 20
    elif choice == "2":
        percentage = 15
    elif choice == "3":
        percentage = 10
    else:
        print("Invalid adjustment type.")
        return

    adjuster = create_demand_adjuster(percentage)

    average_demand = forecast[product_id]
    adjusted_demand = adjuster(average_demand)

    print("\nAdjustment Details")
    print("Product ID:", product_id)
    print("Normal Daily Demand:", round(average_demand, 2))
    print("Adjustment Percentage:", percentage, "%")
    print("Adjusted Daily Demand:", round(adjusted_demand, 2))