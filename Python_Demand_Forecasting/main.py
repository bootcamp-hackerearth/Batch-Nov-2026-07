from app.products import display_products, search_product
from app.sales import display_sales, calculate_total_sales, search_sales
from app.inventory import display_inventory, search_stock, check_low_stock
from app.forecasting import display_forecast, forecast_next_seven_days
from app.events import calculate_adjusted_demand
from app.replenishment_report import display_replenishment_report
from app.exceptions import ProductNotFoundError


def main():
    while True:
        print("\n======================================")
        print(" SUPERMARKET DEMAND FORECASTING SYSTEM")
        print("======================================")
        print("1. View Products")
        print("2. Search Product")
        print("3. View Sales History")
        print("4. Calculate Total Units Sold")
        print("5. Search Sales by Product ID")
        print("6. View Current Inventory")
        print("7. Search Product Stock")
        print("8. Check Low Stock")
        print("9. View Average Daily Demand")
        print("10. Forecast Next 7 Days")
        print("11. Calculate Promotion / Event Adjusted Demand")
        print("12. Generate Replenishment Report")
        print("13. Exit")

        choice = input("\nEnter your choice: ")

        if choice == "1":
            display_products()

        elif choice == "2":
            product_id = input("Enter Product ID: ")

            try:
                search_product(product_id)
            except ProductNotFoundError as error:
                print("\nError:", error)

        elif choice == "3":
            display_sales()

        elif choice == "4":
            calculate_total_sales()

        elif choice == "5":
            product_id = input("Enter Product ID: ")
            search_sales(product_id)

        elif choice == "6":
            display_inventory()

        elif choice == "7":
            product_id = input("Enter Product ID: ")
            search_stock(product_id)

        elif choice == "8":
            check_low_stock()

        elif choice == "9":
            display_forecast()

        elif choice == "10":
            forecast_next_seven_days()

        elif choice == "11":
            calculate_adjusted_demand()

        elif choice == "12":
            display_replenishment_report()

        elif choice == "13":
            print("Thank you for using the system!")
            break

        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()
