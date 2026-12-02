
from dataclasses import dataclass
from datetime import date


@dataclass
class Forecast:
    run_id: str
    sku_id: str
    store_id: str
    week_start: date
    model: str
    units: float
    provisional: bool

    def __post_init__(self):
        if not self.run_id.strip():
            raise ValueError("Run ID cannot be empty")

        if not self.sku_id.strip():
            raise ValueError("SKU ID cannot be empty")

        if not self.store_id.strip():
            raise ValueError("Store ID cannot be empty")

        if not self.model.strip():
            raise ValueError("Model name cannot be empty")

        if not isinstance(self.week_start, date):
            raise TypeError("week_start must be a date")

        if self.units < 0:
            raise ValueError("Forecast units cannot be negative")

        if not isinstance(self.provisional, bool):
            raise TypeError("provisional must be a boolean")
