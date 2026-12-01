
from decimal import Decimal


# Stores product details required for replenishment
class SKU:
    def __init__(
        self,
        sku_id: str,
        category: str,
        case_pack: int,
        moq: int,
        lead_time_days: int,
        unit_cost: Decimal
    ):
        if not sku_id.strip():
            raise ValueError("SKU ID cannot be empty")

        if not category.strip():
            raise ValueError("Category cannot be empty")

        if case_pack < 1:
            raise ValueError("Case pack must be at least 1")

        if moq < 0:
            raise ValueError("MOQ cannot be negative")

        if not 1 <= lead_time_days <= 60:
            raise ValueError("Lead time must be between 1 and 60 days")

        if unit_cost < 0:
            raise ValueError("Unit cost cannot be negative")

        self.sku_id = sku_id.strip()
        self.category = category.strip()
        self.case_pack = case_pack
        self.moq = moq
        self.lead_time_days = lead_time_days
        self.unit_cost = unit_cost

    def display(self) -> None:
        print("SKU ID:", self.sku_id)
        print("Category:", self.category)
        print("Case pack:", self.case_pack)
        print("MOQ:", self.moq)
        print("Lead time:", self.lead_time_days, "days")
        print(f"Unit cost: INR {self.unit_cost:.2f}")


# Stores the details of each supermarket branch
class Store:
    def __init__(
        self,
        store_id: str,
        format: str,
        region: str
    ):
        if not store_id.strip():
            raise ValueError("Store ID cannot be empty")

        format = format.strip().lower()

        if format not in ("flagship", "standard", "express"):
            raise ValueError("Invalid store format")

        self.store_id = store_id.strip()
        self.format = format
        self.region = region.strip()

    def display(self) -> None:
        print("Store ID:", self.store_id)
        print("Store format:", self.format.title())
        print("Region:", self.region)


# Sample records to check the classes through CLI
if __name__ == "__main__":
    products = [
        SKU("SKU001", "Grocery", 6, 12, 5, Decimal("280.00")),
        SKU("SKU002", "Grocery", 10, 20, 4, Decimal("135.00")),
        SKU("SKU003", "Food & Beverages", 12, 24, 3, Decimal("45.00"))
    ]

    stores = [
        Store("STR001", "flagship", "Chennai"),
        Store("STR002", "standard", "Coimbatore"),
        Store("STR003", "express", "Madurai")
    ]

    print("=" * 40)
    print("PRODUCT MASTER DETAILS")
    print("=" * 40)

    for product in products:
        product.display()
        print("-" * 40)

    print("\n" + "=" * 40)
    print("STORE MASTER DETAILS")
    print("=" * 40)

    for store in stores:
        store.display()
        print("-" * 40)
