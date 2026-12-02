
from dataclasses import dataclass

@dataclass
class SKU:
    sku_id: str
    category: str
    case_pack: int
    moq: int
    lead_time_days: int
    unit_cost: float

    def __post_init__(self):
        if not self.sku_id.strip():
            raise ValueError("SKU ID cannot be empty")

        if not self.category.strip():
            raise ValueError("Category cannot be empty")

        if self.case_pack <= 0:
            raise ValueError("Case pack must be positive")

        if self.moq <= 0:
            raise ValueError("MOQ must be positive")

        if self.lead_time_days <= 0:
            raise ValueError("Lead time must be positive")

        if self.unit_cost < 0:
            raise ValueError("Unit cost cannot be negative")
