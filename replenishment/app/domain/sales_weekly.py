from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.validators import clean_text, to_decimal_2, to_week_start

@dataclass
class SalesWeekly:
    sku_id: str             # FK sku, part of primary key
    store_id: str           # FK store, part of primary key
    week_start: date        # Monday of the ISO week, part of primary key
    units: int              # 0 or more
    net_sales: Decimal      # NUMERIC(12,2)
    promo_flag: bool = False    # per F-02
    holiday_flag: bool = False  # per F-02

    def __post_init__(self) -> None:
        self.sku_id = clean_text(self.sku_id, "sku_id")
        self.store_id = clean_text(self.store_id, "store_id")
        self.week_start = to_week_start(self.week_start, "week_start")
        if not isinstance(self.units, int) or self.units < 0:
            raise ValueError("units must be a whole number, 0 or more")
        self.net_sales = to_decimal_2(self.net_sales, "net_sales")
        self.promo_flag = bool(self.promo_flag)
        self.holiday_flag = bool(self.holiday_flag)