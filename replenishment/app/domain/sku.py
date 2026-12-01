"""sku table: product master used for replenishment (TDD section 13)."""
from dataclasses import dataclass
from decimal import Decimal

from app.domain.validators import clean_text


@dataclass
class SKU:
    sku_id: str            # unique product code (primary key)
    category: str          # used for model grouping
    case_pack: int         # must be 1 or more
    moq: int               # minimum order quantity, 0 if none
    lead_time_days: int    # 1 to 60
    unit_cost: Decimal     # cost in INR, 2 decimals

    def __post_init__(self) -> None:
        self.sku_id = clean_text(self.sku_id, "sku_id")
        self.category = clean_text(self.category, "category")
        if self.case_pack < 1:
            raise ValueError("case_pack must be 1 or more")
        if self.moq < 0:
            raise ValueError("moq must be 0 or more")
        if not 1 <= self.lead_time_days <= 60:
            raise ValueError("lead_time_days must be between 1 and 60")
        self.unit_cost = Decimal(str(self.unit_cost)).quantize(Decimal("0.01"))
        if self.unit_cost < 0:
            raise ValueError("unit_cost cannot be negative")