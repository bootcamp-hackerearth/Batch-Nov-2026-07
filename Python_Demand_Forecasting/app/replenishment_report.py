
from collections import defaultdict

from app.importer import import_sales_history, aggregate_weekly
from app.baseline import seasonal_naive_forecast_8w
from app.demand_variability import calculate_sigma_daily
from app.products import load_products
from app.inventory import load_inventory
from app.reorder_decision import calculate_reorder_decision


def generate_replenishment_report():

    # 1. Load sales history
    sales, rejected = import_sales_history("data/sales.csv")

    # 2. Generate 8-week forecasts
    weekly_data = aggregate_weekly(sales)
    forecasts = seasonal_naive_forecast_8w(weekly_data)

    # 3. Calculate daily demand variability
    sigma_values = calculate_sigma_daily(sales)

    # 4. Load products and inventory
    products = load_products()
    inventory = load_inventory()

    # 5. Calculate total forecast for each SKU-store
    forecast_totals = defaultdict(float)

    for record in forecasts:
        key = (record["sku_id"], record["store_id"])
        forecast_totals[key] += record["forecast_units"]

    # 6. Create product lookup
    product_lookup = {
        product.product_id: product
        for product in products
    }

    report = []

    # 7. Generate recommendations for available inventory
    for item in inventory:

        product_id = item["product_id"]
        store_id = item["store_id"]

        key = (product_id, store_id)

        product = product_lookup.get(product_id)

        if product is None or key not in forecast_totals:
            continue

        forecast_units_8w = forecast_totals[key]
        sigma_daily = sigma_values.get(key, 0)

        on_hand = int(item["current_stock"])
        on_order = int(item["on_order"])

        decision = calculate_reorder_decision(
            forecast_units_8w=forecast_units_8w,
            sigma_daily=sigma_daily,
            lead_time_days=product.lead_time_days,
            moq=product.moq,
            case_pack=product.case_pack,
            unit_cost=product.unit_cost,
            on_hand=on_hand,
            on_order=on_order
        )

        report.append({
            "product_id": product_id,
            "store_id": store_id,
            "forecast_units_8w": round(forecast_units_8w, 2),
            "sigma_daily": round(sigma_daily, 2),
            "current_stock": on_hand,
            "on_order": on_order,
            "decision": decision
        })

    return report


def display_replenishment_report():

    report = generate_replenishment_report()

    print("\n========== REPLENISHMENT REPORT ==========")
    print("Store: S001")
    print("-" * 85)

    for item in report:

        print(f"\nProduct ID       : {item['product_id']}")
        print(f"8-Week Forecast  : {item['forecast_units_8w']} units")
        print(f"Daily Sigma      : {item['sigma_daily']}")
        print(f"Current Stock    : {item['current_stock']} units")
        print(f"On Order         : {item['on_order']} units")

        decision = item["decision"]

        if decision is None:
            print("Recommendation   : No reorder required")
        else:
            print(f"Order Quantity   : {decision['order_qty']} units")
            print(f"Order Value      : Rs.{decision['order_value']:.2f}")
            print(f"Approval Status  : {decision['status']}")

        print("-" * 85)
