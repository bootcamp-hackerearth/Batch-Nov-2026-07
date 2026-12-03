from collections import defaultdict, Counter
from data import products


# Decorator to display operation headings
def show_heading(title):
    def decorator(func):
        def wrapper(*args, **kwargs):
            print("\n" + "=" * 45)
            print(title)
            print("=" * 45)

            return func(*args, **kwargs)

        return wrapper

    return decorator


# Group products by category
@show_heading("PRODUCTS BY CATEGORY")
def group_products():
    grouped = defaultdict(list)

    for product in products.values():
        category = product["category"]
        grouped[category].append(product["name"])

    for category, names in grouped.items():
        print(f"{category}: {', '.join(names)}")


# Count products in each category
@show_heading("CATEGORY SUMMARY")
def count_categories():
    category_list = [
        product["category"]
        for product in products.values()
    ]

    counts = Counter(category_list)

    for category, count in counts.items():
        print(f"{category}: {count} products")


# Sort products based on average daily sales
@show_heading("PRODUCTS SORTED BY DEMAND")
def sort_by_demand():
    sorted_products = sorted(
        products.values(),
        key=lambda product: (
            sum(product["sales"]) / len(product["sales"])
        ),
        reverse=True
    )

    for product in sorted_products:
        average = sum(product["sales"]) / len(product["sales"])

        print(
            f"{product['name']}: "
            f"{average:.2f} units/day"
        )