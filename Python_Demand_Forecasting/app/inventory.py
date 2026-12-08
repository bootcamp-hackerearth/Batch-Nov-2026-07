
import csv

INVENTORY_FILE = "data/inventory.csv"


def load_inventory():
    inventory = []

    with open(INVENTORY_FILE, "r", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            inventory.append(row)

    return inventory


def display_inventory():
    inventory = load_inventory()

    print("\n========== CURRENT INVENTORY ==========")

    for item in inventory:
        print(
            f"Product ID: {item['product_id']} | "
            f"Store ID: {item['store_id']} | "
            f"Current Stock: {item['current_stock']} units | "
            f"On Order: {item['on_order']} units"
        )


def search_stock(product_id):
    inventory = load_inventory()

    for item in inventory:
        if item["product_id"].lower() == product_id.lower():
            print("\nStock Found!")
            print("Product ID:", item["product_id"])
            print("Store ID:", item["store_id"])
            print("Current Stock:", item["current_stock"], "units")
            print("On Order:", item["on_order"], "units")
            return

    print("\nProduct not found in inventory.")


def check_low_stock():
    inventory = load_inventory()
    low_stock_found = False

    print("\n========== LOW STOCK PRODUCTS ==========")

    for item in inventory:
        stock = int(item["current_stock"])

        if stock < 25:
            print(
                f"Product ID: {item['product_id']} | "
                f"Store ID: {item['store_id']} | "
                f"Stock: {stock} units"
            )
            low_stock_found = True

    if not low_stock_found:
        print("No products have low stock.")
