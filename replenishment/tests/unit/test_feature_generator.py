
from datetime import date

from app.features.feature_generator import calculate_lag_features
from app.features.feature_generator import calculate_rolling_mean
from app.features.feature_generator import calculate_promo_flag
from app.features.feature_generator import calculate_holiday_flag

def test_calculate_lag_features():

    class DummyRecord:
        week_start = date(2026, 12, 7)

    record = DummyRecord()

    sales_lookup = {
        date(2026, 11, 30): 45,
        date(2026, 11, 9): 40,
        date(2025, 12, 8): 35
    }

    result = calculate_lag_features(record, sales_lookup)

    assert result == (45, 40, 35)




def test_calculate_rolling_mean():

    class DummyRecord:
        week_start = date(2026, 12, 7)

    record = DummyRecord()

    sales_lookup = {
            date(2026, 11, 30): 10,
            date(2026, 11, 23): 20,
            date(2026, 11, 16): 30,
            date(2026, 11, 9): 40
    }

    result = calculate_rolling_mean(record, sales_lookup)

    assert result == 25





def test_calculate_promo_flag():

    class DummyRecord:
        sku_id = "TEST001"
        store_id = "TESTS001"
        week_start = date(2026, 12, 14)

    class DummyPromotion:
        sku_id = "TEST001"
        store_id = "TESTS001"
        start_date = date(2026, 12, 14)
        end_date = date(2026, 12, 16)

    record = DummyRecord()
    promotions = [DummyPromotion()]

    result = calculate_promo_flag(record, promotions)

    assert result is True


def test_calculate_holiday_flag():

    class DummyRecord:
        week_start = date(2026, 12, 21)

    class DummyHoliday:
        holiday_date = date(2026, 12, 25)

    record = DummyRecord()
    holidays = [DummyHoliday()]

    result = calculate_holiday_flag(record, holidays)

    assert result is True
