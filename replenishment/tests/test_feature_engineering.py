
from datetime import date, timedelta
from types import SimpleNamespace

from app.services import build_sales_features


def test_weekly_feature_engineering():
    history = []

    start_date = date(2025, 1, 6)

    for week_number in range(56):
        history.append(
            SimpleNamespace(
                sku_id="SKU001",
                store_id="STORE001",
                week_start=start_date + timedelta(weeks=week_number),
                units=week_number + 10
            )
        )

    features = build_sales_features(history)

    assert len(features) == 56

    latest = features[-1]

    assert latest["lag_1_week"] == 64
    assert latest["lag_4_weeks"] == 61
    assert latest["lag_52_weeks"] == 13

    assert latest["rolling_mean_4_weeks"] == 62.5

    assert latest["week_of_year"] == latest["week_start"].isocalendar().week
