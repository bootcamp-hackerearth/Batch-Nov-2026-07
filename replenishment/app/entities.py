from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4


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



# Stores the weekly sales of a product at a store
class WeeklySales:
    def __init__(
        self,
        sku_id: str,
        store_id: str,
        week_start: date,
        units: int,
        net_sales: Decimal,
        promo_flag: bool = False,
        holiday_flag: bool = False
    ):
        if not sku_id.strip() or not store_id.strip():
            raise ValueError("SKU ID and Store ID cannot be empty")

        if week_start.weekday() != 0:
            raise ValueError("Week must start on Monday")

        if units < 0:
            raise ValueError("Sales units cannot be negative")

        self.sku_id = sku_id.strip()
        self.store_id = store_id.strip()
        self.week_start = week_start
        self.units = units
        self.net_sales = net_sales
        self.promo_flag = promo_flag
        self.holiday_flag = holiday_flag

    def display(self) -> None:
        print("SKU ID:", self.sku_id)
        print("Store ID:", self.store_id)
        print("Week start:", self.week_start)
        print("Units sold:", self.units)
        print(f"Net sales: INR {self.net_sales:.2f}")
        print("Promotion:", "Yes" if self.promo_flag else "No")
        print("Holiday:", "Yes" if self.holiday_flag else "No")


# Stores the predicted demand for a product
class Forecast:
    def __init__(
        self,
        run_id: UUID,
        sku_id: str,
        store_id: str,
        week_start: date,
        model: str,
        units: Decimal,
        provisional: bool = False
    ):
        if not sku_id.strip() or not store_id.strip():
            raise ValueError("SKU ID and Store ID cannot be empty")

        if week_start.weekday() != 0:
            raise ValueError("Forecast week must start on Monday")

        model = model.strip().lower()

        if model != "baseline" and not (
            model.startswith("lgbm_") and model[5:].strip()
        ):
            raise ValueError("Invalid forecast model")

        if units < 0:
            raise ValueError("Forecast units cannot be negative")

        self.run_id = run_id
        self.sku_id = sku_id.strip()
        self.store_id = store_id.strip()
        self.week_start = week_start
        self.model = model
        self.units = units
        self.provisional = provisional

    def display(self) -> None:
        print("Run ID:", self.run_id)
        print("SKU ID:", self.sku_id)
        print("Store ID:", self.store_id)
        print("Forecast week:", self.week_start)
        print("Model:", self.model)
        print(f"Forecast units: {self.units:.2f}")
        print("Provisional:", "Yes" if self.provisional else "No")



# Stores the recommended order details for a product
class ReplenishmentRecommendation:
    def __init__(
        self,
        rec_id: UUID,
        sku_id: str,
        store_id: str,
        created_at: datetime,
        reorder_point: Decimal,
        safety_stock: Decimal,
        order_qty: int,
        order_value: Decimal,
        status: str,
        drivers: list[str]
    ):
        valid_statuses = {
            "pending",
            "approved",
            "rejected",
            "auto_approved"
        }

        if status not in valid_statuses:
            raise ValueError("Invalid recommendation status")

        self.rec_id = rec_id
        self.sku_id = sku_id
        self.store_id = store_id
        self.created_at = created_at
        self.reorder_point = reorder_point
        self.safety_stock = safety_stock
        self.order_qty = order_qty
        self.order_value = order_value
        self.status = status
        self.drivers = drivers.copy()

    def display(self) -> None:
        print("Recommendation ID:", self.rec_id)
        print("SKU ID:", self.sku_id)
        print("Store ID:", self.store_id)
        print("Created at:", self.created_at)
        print(f"Reorder point: {self.reorder_point:.2f}")
        print(f"Safety stock: {self.safety_stock:.2f}")
        print("Order quantity:", self.order_qty)
        print(f"Order value: INR {self.order_value:.2f}")
        print("Status:", self.status)

        print("Drivers:")
        for driver in self.drivers:
            print("-", driver)



# Stores the approval or rejection decision
class Approval:
    def __init__(
        self,
        approval_id: UUID,
        rec_id: UUID,
        approver: str,
        decision: str,
        reason: str,
        decided_at: datetime
    ):
        valid_decisions = ("approve", "reject")

        if decision not in valid_decisions:
            raise ValueError("Invalid approval decision")

        if decision == "reject" and not reason.strip():
            raise ValueError("Reason is required for rejection")

        self.approval_id = approval_id
        self.rec_id = rec_id
        self.approver = approver
        self.decision = decision
        self.reason = reason.strip()
        self.decided_at = decided_at

    def display(self) -> None:
        print("Approval ID:", self.approval_id)
        print("Recommendation ID:", self.rec_id)
        print("Approver:", self.approver)
        print("Decision:", self.decision)
        print("Reason:", self.reason or "Not provided")
        print("Decided at:", self.decided_at)



# Calculates the total units sold across the given records
def calculate_total_units(sales: list[WeeklySales]) -> int:
    return sum(record.units for record in sales)


# Calculates the total sales amount
def calculate_total_sales(sales: list[WeeklySales]) -> Decimal:
    return sum(
        (record.net_sales for record in sales),
        Decimal("0.00")
    )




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
        
    
    # Sample weekly sales of supermarket products
    weekly_sales = [
        WeeklySales(
            "SKU001", "STR001", date(2026, 11, 2),
            120, Decimal("36000.00")
        ),
        WeeklySales(
            "SKU001", "STR001", date(2026, 11, 9),
            135, Decimal("40500.00"), True, True
        ),
        WeeklySales(
            "SKU001", "STR001", date(2026, 11, 16),
            150, Decimal("45000.00")
        ),
        WeeklySales(
            "SKU002", "STR002", date(2026, 11, 16),
            90, Decimal("13500.00")
        )
    ]

    print("\n" + "=" * 40)
    print("WEEKLY SALES DETAILS")
    print("=" * 40)

    for sale in weekly_sales:
        sale.display()
        print("-" * 40)

    # Filter sales using a list comprehension
    rice_sales = [
        sale for sale in weekly_sales
        if sale.sku_id == "SKU001"
    ]

    print("\nSALES SUMMARY")
    print("-" * 40)
    print("Total units sold:", calculate_total_units(weekly_sales))
    print(f"Total net sales: INR {calculate_total_sales(weekly_sales):.2f}")
    print("SKU001 units sold:", calculate_total_units(rice_sales))

    # Use the same run ID for forecasts from one model run
    run_id = uuid4()

    forecasts = [
        Forecast(
            run_id, "SKU001", "STR001",
            date(2026, 11, 23), "baseline",
            Decimal("155.00")
        ),
        Forecast(
            run_id, "SKU001", "STR001",
            date(2026, 11, 23), "lgbm_grocery",
            Decimal("162.50")
        )
    ]

    print("\n" + "=" * 40)
    print("DEMAND FORECAST DETAILS")
    print("=" * 40)

    for forecast in forecasts:
        forecast.display()
        print("-" * 40)
        
        
    
    # Sample replenishment recommendation
    recommendation = ReplenishmentRecommendation(
        rec_id=uuid4(),
        sku_id="SKU001",
        store_id="STR001",
        created_at=datetime.now(timezone.utc),
        reorder_point=Decimal("125.50"),
        safety_stock=Decimal("25.50"),
        order_qty=240,
        order_value=Decimal("67200.00"),
        status="pending",
        drivers=[
            "High forecast demand",
            "Safety stock required for supplier lead time",
            "Available inventory is below reorder point"
        ]
    )

    print("\n" + "=" * 40)
    print("REPLENISHMENT RECOMMENDATION")
    print("=" * 40)
    recommendation.display()

    # Sample approval history for the recommendation
    approval = Approval(
        approval_id=uuid4(),
        rec_id=recommendation.rec_id,
        approver="Rahul",
        decision="approve",
        reason="Stock required to meet expected demand",
        decided_at=datetime.now(timezone.utc)
    )

    print("\n" + "=" * 40)
    print("APPROVAL DETAILS")
    print("=" * 40)
    approval.display()


