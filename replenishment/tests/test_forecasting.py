from datetime import date, timedelta

from app.features.features import WEEK, build_features, promo_flag
from app.models.baseline import baseline_forecast
from tests.test_mysql_regressions import client, upload  # noqa: F401

MONDAY = date(2025, 1, 6)


def test_features_without_a_year_of_history():
    last = build_features({MONDAY + i * WEEK: i for i in range(10)})[-1]
    assert (last["lag_1w"], last["lag_4w"], last["lag_52w"], last["rolling_mean_4w"]) == (8, 5, 0, 6.5)


def test_promotion_needs_three_days():
    assert promo_flag(MONDAY, [(MONDAY, MONDAY + timedelta(days=1))]) == 0
    assert promo_flag(MONDAY, [(MONDAY, MONDAY + timedelta(days=2))]) == 1


def test_baseline_applies_level_ratio():
    series = {MONDAY + i * WEEK: 10 if i < 52 else 20 for i in range(56)}
    assert list(baseline_forecast(series, MONDAY + 55 * WEEK, 1).values()) == [20.0]


def test_run_reports_holdout_accuracy(client):
    rows = "".join(f"S1,T1,{MONDAY + i * WEEK},10,100\n" for i in range(20))
    upload(client, ("sku_id,store_id,sale_date,units,net_sales\n" + rows).encode())
    client.post("/api/v1/forecasts/runs", json={"horizon_weeks": 8})
    report = client.get("/api/v1/accuracy?category=Food").get_json()
    assert report == {"baseline_wape": 0.0, "model_wape": None, "accepted": False}
    assert len(client.get("/api/v1/forecasts?sku_id=S1&store_id=T1").get_json()) == 8
