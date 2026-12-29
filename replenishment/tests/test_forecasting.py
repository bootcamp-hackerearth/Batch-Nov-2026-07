from datetime import date, timedelta

from app.db.models import Inventory, Promotion, ReplenishmentRec, Sku
from app.extensions import database as db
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


def test_model_is_used_when_it_beats_the_baseline(client):
    db.session.add(Promotion(sku_id="S1", start_date=MONDAY, end_date=MONDAY + timedelta(days=6)))
    promo_weeks = set(range(3, 60, 5))
    for i in promo_weeks:
        db.session.add(Promotion(sku_id="S1", start_date=MONDAY + i * WEEK,
                                 end_date=MONDAY + i * WEEK + timedelta(days=6)))
    db.session.commit()
    rows = "".join(f"S1,T1,{MONDAY + i * WEEK},{40 if i in promo_weeks else 10},100\n"
                   for i in range(60))
    upload(client, ("sku_id,store_id,sale_date,units,net_sales\n" + rows).encode())
    assert client.post("/api/v1/forecasts/runs", json={"horizon_weeks": 8}).status_code == 202
    report = client.get("/api/v1/accuracy?category=Food").get_json()
    assert report["accepted"] is True and report["model_wape"] < report["baseline_wape"]
    result = client.get("/api/v1/forecasts?sku_id=S1&store_id=T1").get_json()
    assert len(result) == 8 and {r["model"] for r in result} == {"lgbm_Food"}


def run_with_stock(client, unit_cost):
    db.session.get(Sku, "S1").unit_cost = unit_cost
    db.session.add(Inventory(sku_id="S1", store_id="T1", on_hand=5, on_order=0))
    db.session.commit()
    rows = "".join(f"S1,T1,{MONDAY + i * WEEK},10,100\n" for i in range(20))
    upload(client, ("sku_id,store_id,sale_date,units,net_sales\n" + rows).encode())
    for _ in range(2):
        client.post("/api/v1/forecasts/runs", json={"horizon_weeks": 8})


def test_recommendation_follows_f06_and_is_not_repeated(client):
    run_with_stock(client, 10)
    rec = db.session.query(ReplenishmentRec).one()
    assert (float(rec.safety_stock), float(rec.reorder_point), rec.order_qty) == (12.91, 20.05, 90)
    assert rec.status == "auto_approved" and len(rec.drivers) == 3


def test_expensive_order_waits_for_approval(client):
    run_with_stock(client, 1000)
    result = client.get("/api/v1/recommendations?status=pending").get_json()
    assert len(result) == 1 and result[0]["order_qty"] == 90
