
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ReplenishmentRec:
    rec_id: str
    sku_id: str
    store_id: str
    created_at: datetime
    reorder_point: float
    safety_stock: float
    order_qty: int
    order_value: float
    status: str
    drivers: list[str] = field(default_factory=list)

    def __post_init__(self):
        # Validate identifiers
        if not self.rec_id.strip():
            raise ValueError("Recommendation ID cannot be empty")

        if not self.sku_id.strip():
            raise ValueError("SKU ID cannot be empty")

        if not self.store_id.strip():
            raise ValueError("Store ID cannot be empty")

        # Validate numeric values
        if self.reorder_point < 0:
            raise ValueError("Reorder point cannot be negative")

        if self.safety_stock < 0:
            raise ValueError("Safety stock cannot be negative")

        if self.order_qty < 0:
            raise ValueError("Order quantity cannot be negative")

        if self.order_value < 0:
            raise ValueError("Order value cannot be negative")

        # Validate status
        allowed_statuses = {
            "pending",
            "auto_approved",
            "approved",
            "rejected"
        }

        if self.status not in allowed_statuses:
            raise ValueError(f"Invalid recommendation status: {self.status}")

        # Validate drivers
        if not isinstance(self.drivers, list):
            raise TypeError("Drivers must be a list")

        if not all(isinstance(driver, str) for driver in self.drivers):
            raise TypeError("Every driver must be a string")
