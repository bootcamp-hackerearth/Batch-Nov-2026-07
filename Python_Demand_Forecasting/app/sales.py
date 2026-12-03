
import csv


SALES_FILE = "data/sales.csv"


def load_sales():
    sales = []

    try:
        with open(SALES_FILE, "r", newline="") as file:
            reader = csv.DictReader(file)

            for row in reader:
                sales.append(row)

    except FileNotFoundError:
        print("Error: Sales file not found.")

    except Exception as error:
        print("Error loading sales data:", error)

    return sales


def display_sales():
    sales = load_sales()

    print("\n========== SALES HISTORY ==========")

    for record in sales:
        print(
            f"Product ID: {record['product_id']} | "
            f"Date: {record['sale_date']} | "
            f"Units Sold: {record['units_sold']}"
        )


def calculate_total_sales():
    sales = load_sales()
    totals = {}

    for record in sales:
        product_id = record["product_id"]
        units = int(record["units_sold"])

        if product_id in totals:
            totals[product_id] += units
        else:
            totals[product_id] = units

    print("\n========== TOTAL UNITS SOLD ==========")

    for product_id, total in totals.items():
        print(f"{product_id}: {total} units")


def search_sales(product_id):
    sales = load_sales()
    found = False

    print(f"\n========== SALES FOR {product_id} ==========")

    for record in sales:
        if record["product_id"].lower() == product_id.lower():
            print(
                f"Date: {record['sale_date']} | "
                f"Units Sold: {record['units_sold']}"
            )
            found = True

    if not found:
        print("No sales records found for this product.")
        
def generate_sales_records():

    with open(SALES_FILE, "r", newline="") as file:
        reader = csv.DictReader(file)

        for record in reader:
            yield record
