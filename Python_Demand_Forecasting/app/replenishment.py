import csv
import math

from app.forecasting import calculate_average_demand
from app.inventory import load_inventory


def calculate_replenishment():
    forecast = calculate_average_demand()
    inventory = load_inventory()

    report = []

    for item in inventory:
        product_id = item["product_id"]
        current_stock = int(item["current_stock"])

        if product_id not in forecast:
            continue

        daily_demand = forecast[product_id]
        seven_day_demand = daily_demand * 7

        reorder_quantity = math.ceil(
            max(0, seven_day_demand - current_stock)
        )

        status = (
            "Reorder Required"
            if reorder_quantity > 0
            else "Stock Sufficient"
        )

        report.append({
            "product_id": product_id,
            "current_stock": current_stock,
            "expected_demand": round(seven_day_demand, 2),
            "reorder_quantity": reorder_quantity,
            "status": status
        })

    print("\n========== REPLENISHMENT REPORT ==========")

    for item in report:
        print(item)

    with open("reports/replenishment_report.csv", "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=report[0].keys())
        writer.writeheader()
        writer.writerows(report)

    print("\nReport saved successfully!")