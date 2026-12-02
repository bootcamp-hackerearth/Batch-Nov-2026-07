from replenishment.app.ingest.importer import (
    import_sales,
    aggregate_weekly_sales
)

file_path = "replenishment/data/sample/sales.csv"

# Import daily sales
sales = import_sales(file_path)

print("DAILY SALES")
print(sales)

# Aggregate daily sales into weekly sales
weekly_sales = aggregate_weekly_sales(sales)

print("\nWEEKLY SALES")
print(weekly_sales)

print("\nTotal Weekly Records:", len(weekly_sales))