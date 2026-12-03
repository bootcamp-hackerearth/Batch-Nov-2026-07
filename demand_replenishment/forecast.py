from abc import ABC, abstractmethod

from data import select_product, adjustment_factors
from utils import show_heading


# Calculate average daily demand
def calculate_average(sales: list[int]) -> float:
    if len(sales) == 0:
        return 0.0

    return sum(sales) / len(sales)


# Closure for demand adjustment
def create_adjustment(factor: float):
    def adjust(demand: float) -> float:
        return demand + (demand * factor)

    return adjust


# Abstract parent class
class Forecast(ABC):

    def __init__(self, sales):
        self.sales = sales

    @abstractmethod
    def predict(self):
        pass


# Basic forecasting class
class BasicForecast(Forecast):

    def predict(self):
        return calculate_average(self.sales)

    def __str__(self):
        return "Basic Demand Forecast"


# Adjusted forecasting class
class AdjustedForecast(Forecast):

    def __init__(self, sales, factor):
        super().__init__(sales)
        self.factor = factor

    def predict(self):
        average = calculate_average(self.sales)

        adjust = create_adjustment(self.factor)

        return adjust(average)

    def __str__(self):
        return "Adjusted Demand Forecast"


# Select expected sales condition
def select_demand_factor():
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
        return None

    key, description = options[choice]
    factor = adjustment_factors[key]

    return description, factor


# Display demand calculation
@show_heading("DEMAND CALCULATION")
def display_demand():
    product = select_product()

    if product is None:
        return

    sales = product["sales"]

    basic_forecast = BasicForecast(sales)
    average = basic_forecast.predict()

    print(f"\nProduct: {product['name']}")
    print(f"Total historical sales: {sum(sales)} units")
    print(f"Number of days: {len(sales)}")
    print(f"Average daily demand: {average:.2f} units")

    selection = select_demand_factor()

    if selection is None:
        return

    description, factor = selection

    if factor == 0:
        forecast = BasicForecast(sales)
    else:
        forecast = AdjustedForecast(sales, factor)

    adjusted_demand = forecast.predict()
    additional_demand = adjusted_demand - average

    print("\nDEMAND RESULT")
    print("-" * 45)
    print(f"Product: {product['name']}")
    print(f"Forecast method: {forecast}")
    print(f"Base demand: {average:.2f} units/day")
    print(f"Selected condition: {description}")
    print(f"Adjustment: {factor * 100:.0f}%")
    print(f"Additional demand: {additional_demand:.2f} units/day")
    print(f"Adjusted demand: {adjusted_demand:.2f} units/day")
    print(f"Estimated weekly demand: {adjusted_demand * 7:.2f} units")
    print("-" * 45)