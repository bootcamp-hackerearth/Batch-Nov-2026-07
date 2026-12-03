def calculate_reorder_quantity(predicted_demand, current_stock):
    reorder_quantity = predicted_demand - current_stock

    if reorder_quantity < 0:
        return 0

    return reorder_quantity


def get_replenishment_plan(forecasts, inventory):
    plan = []

    for product_id, predicted_demand in forecasts.items():
        current_stock = inventory[product_id].get_stock()

        quantity = calculate_reorder_quantity(
            predicted_demand,
            current_stock
        )

        if quantity > 0:
            plan.append({
                "product_id": product_id,
                "current_stock": current_stock,
                "predicted_demand": predicted_demand,
                "reorder_quantity": quantity
            })

    return plan
def save_replenishment_report(plan):
    import csv

    with open("reports/replenishment_report.csv", "w", newline="") as file:
        fieldnames = [
            "product_id",
            "current_stock",
            "predicted_demand",
            "reorder_quantity"
        ]

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(plan)

    print("Replenishment report saved successfully!")