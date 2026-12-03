
from typing import Dict

from app.sales import load_sales
from app.decorators import show_message


def calculate_average_demand() -> Dict[str, float]:
    sales = load_sales()

    total_units: Dict[str, int] = {}
    total_days: Dict[str, int] = {}

    for record in sales:
        product_id: str = record["product_id"]
        units: int = int(record["units_sold"])

        if product_id not in total_units:
            total_units[product_id] = 0
            total_days[product_id] = 0

        total_units[product_id] += units
        total_days[product_id] += 1

    average_demand: Dict[str, float] = {}

    for product_id in total_units:
        average = total_units[product_id] / total_days[product_id]
        average_demand[product_id] = average

    return average_demand


@show_message
def display_forecast() -> None:
    forecast = calculate_average_demand()

    print("\n========== AVERAGE DAILY DEMAND ==========")

    for product_id, average in forecast.items():
        print(f"{product_id}: {average:.2f} units per day")


def forecast_next_seven_days() -> None:
    forecast = calculate_average_demand()

    print("\n========== 7-DAY DEMAND FORECAST ==========")

    for product_id, average in forecast.items():
        predicted_demand = average * 7

        print(
            f"{product_id}: "
            f"{predicted_demand:.2f} units expected"
        )
