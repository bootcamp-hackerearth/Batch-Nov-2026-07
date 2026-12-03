from data import (
    display_products,
    display_sales,
    display_categories,
    get_product
)

from utils import (
    group_products,
    count_categories,
    sort_by_demand
)

from forecast import display_demand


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
        print("9. Exit")

        choice = input("\nEnter your choice: ").strip()

        if choice == "1":
            display_products()

        elif choice == "2":
            display_sales()

        elif choice == "3":
            display_categories()

        elif choice == "4":
            product_id = input("Enter product ID: ")
            product = get_product(product_id)

            if product:
                print("\nPRODUCT INFORMATION")
                print(f"Name: {product['name']}")
                print(f"Category: {product['category']}")
                print(f"Price: Rs. {product['price']}")
                print(f"Stock: {product['stock']} units")
                print(f"Lead time: {product['lead_time']} days")
                print(f"MOQ: {product['moq']} units")
            else:
                print("Product not found.")

        elif choice == "5":
            group_products()

        elif choice == "6":
            count_categories()

        elif choice == "7":
            sort_by_demand()

        elif choice == "8":
            display_demand()

        elif choice == "9":
            print("Thank you for using the application!")
            break

        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()