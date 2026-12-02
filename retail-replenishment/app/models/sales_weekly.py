
from dataclasses import dataclass
from datetime import date


@dataclass
class SalesWeekly:
    sku_id: str
    store_id: str
    week_start: date
    units: float
    net_sales: float
    promo_flag: bool
    holiday_flag: bool

    def __post_init__(self):
        if not self.sku_id.strip():
            raise ValueError("SKU ID cannot be empty")

        if not self.store_id.strip():
            raise ValueError("Store ID cannot be empty")

        if not isinstance(self.week_start, date):
            raise TypeError("week_start must be a date")

        if self.units < 0:
            raise ValueError("Units cannot be negative")

        if self.net_sales < 0:
            raise ValueError("Net sales cannot be negative")

        if not isinstance(self.promo_flag, bool):
            raise TypeError("promo_flag must be a boolean")

        if not isinstance(self.holiday_flag, bool):
            raise TypeError("holiday_flag must be a boolean")
