#Feature building (F-02): weekly features for each SKU-store.
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable, List, Mapping, Optional, Set, Tuple

from app.domain.validators import clean_text, to_week_start

FEATURE_COLUMNS = ("lag_1w", "lag_4w", "lag_52w", "rolling_mean_4w","week_of_year", "promo_flag", "holiday_flag",)
PROMO_MIN_DAYS = 3  # F-02: promo_flag = 1 if a promotion covered at least 3 days

@dataclass(frozen=True)
class Promotion:
    #One promotion window. sku_id or store_id of None means 'all'
    start: date
    end: date
    sku_id: Optional[str] = None
    store_id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError("promotion end cannot be before start")

    def applies_to(self, sku_id: str, store_id: str) -> bool:
        return (self.sku_id in (None, sku_id)) and (self.store_id in (None, store_id))

    def days_in_week(self, week_start: date) -> Set[date]:
        #The days of this week (Mon-Sun) that fall inside the promotion
        days = {week_start + timedelta(days=i) for i in range(7)}
        return {d for d in days if self.start <= d <= self.end}


@dataclass(frozen=True)
class FeatureRow:
    sku_id: str
    store_id: str
    week_start: date
    lag_1w: float
    lag_4w: float
    lag_52w: float
    rolling_mean_4w: float
    week_of_year: int
    promo_flag: int
    holiday_flag: int

    def features(self) -> dict:
        #Only the model inputs, in FEATURE_COLUMNS order
        return {name: getattr(self, name) for name in FEATURE_COLUMNS}

#Builds F-02 features from weekly units, promotions and holidays
class FeatureBuilder:

    def __init__(self, weekly_units: Mapping[Tuple[str, str, date], float],
                 promotions: Iterable[Promotion] = (),
                 holidays: Iterable[date] = ()):
        self._units = {}
        for (sku_id, store_id, week), units in weekly_units.items():
            self._units[(sku_id, store_id, to_week_start(week, "week_start"))] = units
        self._promotions = tuple(promotions)
        self._holidays = frozenset(holidays)

    @classmethod
    def from_import(cls, result, promotions: Iterable[Promotion] = (),
                    holidays: Iterable[date] = ()) -> "FeatureBuilder":
        #Build from an ImportResult (F-01): its weekly totals hold [units, net_sales]
        weekly_units = {key: totals[0] for key, totals in result.weekly.items()}
        return cls(weekly_units, promotions, holidays)

    def _units_back(self, sku_id: str, store_id: str, week: date, weeks_back: int) -> float:
        return self._units.get((sku_id, store_id, week - timedelta(weeks=weeks_back)), 0)

    def _promo_flag(self, sku_id: str, store_id: str, week: date) -> int:
        days: Set[date] = set()
        for promo in self._promotions:
            if promo.applies_to(sku_id, store_id):
                days |= promo.days_in_week(week)
        return 1 if len(days) >= PROMO_MIN_DAYS else 0

    def _holiday_flag(self, week: date) -> int:
        return 1 if any(week + timedelta(days=i) in self._holidays for i in range(7)) else 0

    def build(self, sku_id: str, store_id: str, week_start) -> FeatureRow:
        sku_id = clean_text(sku_id, "sku_id")
        store_id = clean_text(store_id, "store_id")
        week = to_week_start(week_start, "week_start")
        previous_4 = [self._units_back(sku_id, store_id, week, k) for k in range(1, 5)]
        return FeatureRow(
            sku_id=sku_id,
            store_id=store_id,
            week_start=week,
            lag_1w=self._units_back(sku_id, store_id, week, 1),
            lag_4w=self._units_back(sku_id, store_id, week, 4),
            lag_52w=self._units_back(sku_id, store_id, week, 52),
            rolling_mean_4w=sum(previous_4) / 4,
            week_of_year=week.isocalendar()[1],
            promo_flag=self._promo_flag(sku_id, store_id, week),
            holiday_flag=self._holiday_flag(week),
        )

    def build_series(self, sku_id: str, store_id: str, first_week, last_week) -> List[FeatureRow]:
        #One FeatureRow per week from first_week to last_week, inclusive
        first = to_week_start(first_week, "first_week")
        last = to_week_start(last_week, "last_week")
        if last < first:
            raise ValueError("last_week cannot be before first_week")
        rows, week = [], first
        while week <= last:
            rows.append(self.build(sku_id, store_id, week))
            week += timedelta(weeks=1)
        return rows