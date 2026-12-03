
from app.products import load_products
from app.sales import load_sales, get_total_sales
from app.inventory import load_inventory
from app.forecasting import (
    calculate_average_sales,
    NormalForecast,
    SeasonalForecast
)
from app.events import get_seasonal_event
from app.replenishment import (
    get_replenishment_plan,
    save_replenishment_report
)
from app.decorators import show_forecast
from app.entities import SalesEntity
from app.closures import calculate_product_discount
from app.exceptions import safe_check_product


def main():
    print("===== SUPERMARKET DEMAND FORECASTING =====")

    product_id = input("Enter Product ID: ").strip().upper()

    products = load_products()
    sales = load_sales()
    inventory = load_inventory()

    selected_product = safe_check_product(product_id, products)

    if selected_product is None:
        return

    print("\n===== PRODUCT DETAILS =====")
    print("Product ID:", selected_product.product_id)
    print("Product Name:", selected_product.product_name)
    print("Category:", selected_product.category)
    print("Unit Price: Rs.", selected_product.unit_price)

    discounted_price = calculate_product_discount(
        selected_product.unit_price
    )

    print("Price After 10% Discount: Rs.", discounted_price)

    total_sales = get_total_sales(sales, product_id)
    average_sales = calculate_average_sales(sales, product_id)

    sales_entity = SalesEntity(
        product_id,
        selected_product.product_name,
        total_sales
    )

    print("\n===== SALES DETAILS =====")
    print(sales_entity)
    print("Total Sales:", total_sales)
    print("Average Daily Sales:", average_sales)

    event = get_seasonal_event("2026-12-03")

    if event == "Regular Season":
        forecast = NormalForecast()
    else:
        forecast = SeasonalForecast()

    adjusted_demand = forecast.calculate_demand(sales, product_id)

    print("\n===== DEMAND FORECAST =====")
    print("Seasonal Event:", event)
    show_forecast(selected_product.product_name, adjusted_demand)

    current_stock = inventory[product_id].get_stock()
    reorder_level = inventory[product_id].reorder_level

    print("\n===== INVENTORY DETAILS =====")
    print("Current Stock:", current_stock)
    print("Reorder Level:", reorder_level)

    forecasts = {product_id: adjusted_demand}
    plan = get_replenishment_plan(forecasts, inventory)

    print("\n===== REPLENISHMENT RESULT =====")

    if plan:
        print("Reorder Quantity:", plan[0]["reorder_quantity"])
    else:
        print("No replenishment required.")

    save_replenishment_report(plan)

    print("\n===== PROJECT COMPLETED =====")


if __name__ == "__main__":
    main()
