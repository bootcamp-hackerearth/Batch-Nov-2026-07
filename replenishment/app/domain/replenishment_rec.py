from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID
from app.domain.validators import clean_text, to_decimal_2, to_utc_datetime, to_uuid

STATUSES = ("pending", "approved", "rejected", "auto_approved")
FINAL_STATUSES = frozenset({"approved", "rejected", "auto_approved"})
ALLOWED_TRANSITIONS = {"pending": {"approved", "rejected"}}

@dataclass
class ReplenishmentRec:
    rec_id: UUID
    sku_id: str
    store_id: str
    created_at: datetime        # UTC
    reorder_point: Decimal      # NUMERIC(10,2), per F-06
    safety_stock: Decimal       # NUMERIC(10,2), per F-06
    order_qty: int              # multiple of case_pack (checked in F-06)
    order_value: Decimal        # NUMERIC(14,2) = order_qty x unit_cost
    status: str                 # pending, approved, rejected or auto_approved
    drivers: list               # list of strings (F-08)

    def __post_init__(self) -> None:
        self.rec_id = to_uuid(self.rec_id, "rec_id")
        self.sku_id = clean_text(self.sku_id, "sku_id")
        self.store_id = clean_text(self.store_id, "store_id")
        self.created_at = to_utc_datetime(self.created_at, "created_at")
        self.reorder_point = to_decimal_2(self.reorder_point, "reorder_point")
        self.safety_stock = to_decimal_2(self.safety_stock, "safety_stock")

        if not isinstance(self.order_qty, int) or self.order_qty < 0:
            raise ValueError("order_qty must be a whole number, 0 or more")
        
        self.order_value = to_decimal_2(self.order_value, "order_value")
        if self.reorder_point < 0 or self.safety_stock < 0 or self.order_value < 0:
            raise ValueError("reorder_point, safety_stock and order_value cannot be negative")
        
        self.status = clean_text(self.status, "status").lower()
        if self.status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        
        if not isinstance(self.drivers, (list, tuple)) or not all(isinstance(d, str) and d.strip() for d in self.drivers):
            raise ValueError("drivers must be a list of non-empty text lines")
        self.drivers = [d.strip() for d in self.drivers]