"""forecast table: forecast rows per model run (TDD section 13)."""
import uuid
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.validators import clean_text, to_decimal_2, to_week_start

@dataclass
class Forecast:
    run_id: uuid.UUID       # forecast run identifier
    sku_id: str
    store_id: str
    week_start: date        # forecast week (a Monday)
    model: str              # "baseline", "lgbm_<category>" or "category_average"
    units: Decimal          # NUMERIC(10,2), forecast units
    provisional: bool = False   # true for new products (F-09)

    def __post_init__(self) -> None:
        if isinstance(self.run_id, str):
            self.run_id = uuid.UUID(self.run_id)
        self.sku_id = clean_text(self.sku_id, "sku_id")
        self.store_id = clean_text(self.store_id, "store_id")
        self.week_start = to_week_start(self.week_start, "week_start")
        self.model = clean_text(self.model, "model")
        if self.model not in ("baseline", "category_average") and not self.model.startswith("lgbm_"):
            raise ValueError("model must be 'baseline', 'category_average' or 'lgbm_<category>'")
        self.units = to_decimal_2(self.units, "units")
        self.provisional = bool(self.provisional)