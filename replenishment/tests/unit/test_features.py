"""F-02: Promotion, FeatureRow and FeatureBuilder."""
from datetime import date, timedelta

import pytest

from app.features.features import FEATURE_COLUMNS, FeatureBuilder, Promotion

T = date(2026, 12, 7)                                                  # a Monday


def wk(n):
    return T - timedelta(weeks=n)


def test_promotion_days_in_week_and_scope():
    promo = Promotion(date(2026, 12, 8), date(2026, 12, 10), sku_id="S1")
    assert promo.days_in_week(T) == {date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10)}
    assert promo.days_in_week(date(2026, 12, 14)) == set()
    assert promo.applies_to("S1", "any") and not promo.applies_to("S2", "any")
    assert Promotion(date(2026, 12, 8), date(2026, 12, 8)).applies_to("x", "y")        # None means all


def test_promotion_end_before_start_is_rejected():
    with pytest.raises(ValueError):
        Promotion(date(2026, 12, 10), date(2026, 12, 8))


def make_builder():
    units = {("S1", "ST1", wk(1)): 10, ("S1", "ST1", wk(2)): 20, ("S1", "ST1", wk(3)): 30,
             ("S1", "ST1", wk(4)): 40, ("S1", "ST1", wk(52)): 7}
    promos = [Promotion(date(2026, 12, 8), date(2026, 12, 10), sku_id="S1"),
              Promotion(date(2026, 12, 14), date(2026, 12, 15), sku_id="S1"),
              Promotion(date(2026, 12, 8), date(2026, 12, 10), sku_id="OTHER")]
    return FeatureBuilder(units, promos, {date(2026, 12, 25)})


def test_feature_row_by_hand():
    row = make_builder().build(" S1 ", "ST1", T)
    assert (row.lag_1w, row.lag_4w, row.lag_52w) == (10, 40, 7)
    assert row.rolling_mean_4w == 25 and row.week_of_year == 50
    assert (row.promo_flag, row.holiday_flag) == (1, 0)
    assert tuple(row.features()) == FEATURE_COLUMNS


@pytest.mark.parametrize("sku, week, promo, holiday, woy", [
    ("S1", date(2026, 12, 14), 0, 0, 51),          # a 2-day promotion does not count
    ("S2", T, 0, 0, 50),                           # no promotion for this SKU
    ("S1", date(2026, 12, 21), 0, 1, 52),          # week with 25 December
    ("S1", date(2026, 12, 28), 0, 0, 53),          # ISO week 53
])
def test_flags_and_week_of_year(sku, week, promo, holiday, woy):
    row = make_builder().build(sku, "ST1", week)
    assert (row.promo_flag, row.holiday_flag, row.week_of_year) == (promo, holiday, woy)


def test_missing_history_is_zero():
    row = FeatureBuilder({}).build("S1", "ST1", T)
    assert (row.lag_1w, row.lag_4w, row.lag_52w, row.rolling_mean_4w) == (0, 0, 0, 0)


def test_60_week_dataset():
    start = date(2026, 1, 5)
    builder = FeatureBuilder({("S1", "ST1", start + timedelta(weeks=i)): i + 1 for i in range(60)})
    rows = builder.build_series("S1", "ST1", start, start + timedelta(weeks=59))
    assert len(rows) == 60 and rows[51].lag_52w == 0 and rows[52].lag_52w == 1


def test_build_series_rejects_reversed_range():
    with pytest.raises(ValueError):
        FeatureBuilder({}).build_series("S1", "ST1", T, wk(1))


def test_keys_must_be_mondays():
    with pytest.raises(ValueError, match="Monday"):
        FeatureBuilder({("S1", "ST1", date(2026, 12, 8)): 1})


def test_from_import(sales_import):
    row = FeatureBuilder.from_import(sales_import).build("SKU001", "ST01", date(2026, 12, 7))
    assert row.lag_1w == sales_import.weekly[("SKU001", "ST01", date(2026, 11, 30))][0]
