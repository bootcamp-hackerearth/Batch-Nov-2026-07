from decimal import Decimal

from replenishment_rules.engine import generate_recommendation


def display_recommendation(title, data):
    print("\n" + "=" * 50)
    print(title)
    print("=" * 50)

    result = generate_recommendation(**data)

    if result is None:
        print("No replenishment recommendation generated.")
        return

    print("SKU ID             :", result["sku_id"])
    print("Store ID           :", result["store_id"])
    print("Daily demand       :", result["daily_demand"])
    print("Safety stock       :", result["safety_stock"])
    print("Inventory position :", result["inventory_position"])
    print("Reorder point      :", result["reorder_point"])
    print("Order quantity     :", result["order_qty"])
    print("Order value (INR)  :", result["order_value"])
    print("Approval status    :", result["status"])

    print("\nRecommendation Drivers:")

    for driver in result["drivers"]:
        print("-", driver)


def main():
    print("POD 07 - DEMAND FORECASTING & REPLENISHMENT")
    print("Common Replenishment Rules Module")

    sample_data = {
        "sku_id": "P001",
        "store_id": "S001",
        "forecast_units_8w": 560,
        "sigma_daily": 4,
        "lead_time_days": 5,
        "on_hand": 20,
        "on_order": 10,
        "moq": 24,
        "case_pack": 6,
        "unit_cost": Decimal("60.00"),
        "has_valid_forecast": True
    }

    display_recommendation(
        "SCENARIO 1 - AUTOMATIC APPROVAL",
        sample_data
    )

    pending_data = sample_data.copy()
    pending_data["unit_cost"] = Decimal("100.00")

    display_recommendation(
        "SCENARIO 2 - PENDING APPROVAL",
        pending_data
    )

    sufficient_data = sample_data.copy()
    sufficient_data["on_hand"] = 100

    display_recommendation(
        "SCENARIO 3 - SUFFICIENT INVENTORY",
        sufficient_data
    )

    invalid_data = sample_data.copy()
    invalid_data["has_valid_forecast"] = False

    display_recommendation(
        "SCENARIO 4 - INVALID FORECAST",
        invalid_data
    )


if __name__ == "__main__":
    main()