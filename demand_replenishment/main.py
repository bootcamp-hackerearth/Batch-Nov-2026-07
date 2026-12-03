from accuracy import evaluate_forecast

from data import (
    display_products,
    display_sales,
    display_categories,
    select_product
)

from utils import (
    group_products,
    count_categories,
    sort_by_demand
)

from forecast import display_demand

from replenishment import (
    display_inventory_status,
    display_low_stock,
    recommend_replenishment
)

from approvals import (
    display_orders,
    manage_approvals,
    save_order_report
)

from api import fetch_external_products


def main():

    print("=" * 45)
    print("DEMAND FORECASTING AND REPLENISHMENT")
    print("=" * 45)

    while True:

        print("\n1. View Products")
        print("2. View Sales History")
        print("3. View Categories")
        print("4. Search Product")
        print("5. Group Products by Category")
        print("6. View Category Summary")
        print("7. Sort Products by Demand")
        print("8. Calculate Product Demand")
        print("9. Check Inventory Status")
        print("10. View Low-Stock Products")
        print("11. Recommend Replenishment")
        print("12. View Replenishment Orders")
        print("13. Manage Order Approvals")
        print("14. Save Order Report")
        print("15. View External Sample Products")
        print("16. Evaluate Forecast Accuracy")
        print("17. Exit")


        choice = input("\nEnter your choice: ").strip()

        if choice == "1":
            display_products()

        elif choice == "2":
            display_sales()

        elif choice == "3":
            display_categories()

        elif choice == "4":
            product = select_product()

            if product:
                print("\nPRODUCT INFORMATION")
                print(f"Name: {product['name']}")
                print(f"Category: {product['category']}")
                print(f"Price: Rs. {product['price']}")
                print(f"Stock: {product['stock']} units")
                print(f"Lead time: {product['lead_time']} days")
                print(f"MOQ: {product['moq']} units")

        elif choice == "5":
            group_products()

        elif choice == "6":
            count_categories()

        elif choice == "7":
            sort_by_demand()

        elif choice == "8":
            display_demand()

        elif choice == "9":
            display_inventory_status()

        elif choice == "10":
            display_low_stock()

        elif choice == "11":
            recommend_replenishment()

        elif choice == "12":
            display_orders()

        elif choice == "13":
            manage_approvals()

        elif choice == "14":
            save_order_report()

        elif choice == "15":
            fetch_external_products()

        elif choice == "16":
            evaluate_forecast()

        elif choice == "17":
            print("Thank you for using the application!")
            break

        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()