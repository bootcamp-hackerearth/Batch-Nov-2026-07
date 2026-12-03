
import csv


class Inventory:
    def __init__(self, product_id, current_stock, reorder_level):
        self.product_id = product_id
        self.__current_stock = current_stock
        self.reorder_level = reorder_level

    def get_stock(self):
        return self.__current_stock

    def update_stock(self, quantity):
        if quantity >= 0:
            self.__current_stock = quantity

    def check_low_stock(self):
        return self.__current_stock <= self.reorder_level


def load_inventory():
    inventory = {}

    with open("data/inventory.csv", "r") as file:
        reader = csv.DictReader(file)

        for row in reader:
            product = Inventory(
                row["product_id"],
                int(row["current_stock"]),
                int(row["reorder_level"])
            )

            inventory[row["product_id"]] = product

    return inventory


def check_low_stock(inventory):
    low_stock = []

    for product_id, details in inventory.items():
        if details.check_low_stock():
            low_stock.append(product_id)

    return low_stock
