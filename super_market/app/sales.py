import csv


def load_sales():
    sales = []

    with open("data/sales.csv", "r") as file:
        reader = csv.DictReader(file)

        for row in reader:
            sale = {
                "date": row["date"],
                "product_id": row["product_id"],
                "quantity_sold": int(row["quantity_sold"])
            }

            sales.append(sale)

    return sales


def get_total_sales(sales, product_id):
    total = 0

    for sale in sales:
        if sale["product_id"] == product_id:
            total += sale["quantity_sold"]

    return total