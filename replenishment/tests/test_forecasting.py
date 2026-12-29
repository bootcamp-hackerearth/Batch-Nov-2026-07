from datetime import date, datetime, timedelta
from io import BytesIO
from zoneinfo import ZoneInfo

from app.db.models import (
    AppUser, Approval, ForecastRun, Inventory, Promotion, ReplenishmentRec, SalesReturn, SalesWeekly, Sku,
)
from app.jobs.scheduler import build_scheduler, daily_recommendations, weekly_forecast
from app.extensions import database as db
from werkzeug.security import generate_password_hash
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


def test_returns_are_stored_without_changing_sales(client):
    header = b"sku_id,store_id,sale_date,units,net_sales\n"
    upload(client, header + b"S1,T1,2026-12-07,10,100\n")
    response = client.post("/api/v1/sales/import", data={
        "returns": "true",
        "file": (BytesIO(header + b"S1,T1,2026-12-07,-2,-20\nS1,T1,2026-12-07,3,30\n"), "r.csv")})
    body = response.get_json()
    assert (body["rows_loaded"], body["rows_rejected"]) == (1, 1)
    assert db.session.query(SalesReturn).one().units == -2
    assert db.session.query(SalesWeekly).one().units == 10
    assert response.headers["X-Request-ID"]


def test_jobs_run_on_the_required_schedule(client):
    jobs = {j.id: j for j in build_scheduler(client.application).get_jobs()}
    now = datetime(2026, 12, 30, tzinfo=ZoneInfo("Asia/Kolkata"))
    weekly = jobs["weekly_forecast"].trigger.get_next_fire_time(None, now)
    daily = jobs["daily_recommendations"].trigger.get_next_fire_time(None, now)
    assert (weekly.day, weekly.hour, weekly.strftime("%a")) == (3, 2, "Sun")
    assert (daily.day, daily.hour) == (30, 6)
    weekly_forecast(client.application)
    daily_recommendations(client.application)
    assert db.session.query(ForecastRun).one().status == "completed"


def test_login_and_roles(client, monkeypatch):
    monkeypatch.setenv("AUTH_ENABLED", "true")
    for name, role in (("p1", "planner"), ("m1", "category_manager")):
        db.session.add(AppUser(user_id=name, role=role,
                               password_hash=generate_password_hash("secret123")))
    db.session.add(ReplenishmentRec(rec_id="r1", sku_id="S1", store_id="T1", reorder_point=1,
                                    safety_stock=1, order_qty=6, order_value=60000,
                                    status="pending", drivers=[]))
    db.session.commit()

    def auth(user):
        body = {"user_id": user, "password": "secret123"}
        token = client.post("/api/v1/auth/login", json=body).get_json()["token"]
        return {"Authorization": f"Bearer {token}"}

    url = "/api/v1/recommendations/r1/decision"
    assert client.get("/api/v1/recommendations").status_code == 401
    assert client.post(url, json={"decision": "approve"}, headers=auth("p1")).status_code == 403
    ok = client.post(url, json={"decision": "approve", "approver": "x"}, headers=auth("m1"))
    assert ok.status_code == 200
    assert db.session.query(Approval).one().approver == "m1"
    assert client.get("/dashboard").status_code == 200


def test_bad_input_is_rejected_cleanly(client):
    header = b"sku_id,store_id,sale_date,units,net_sales\n"
    for row in (b"S1,T1,2099-01-05,1,10\n", b"S1,T1,2026-12-07,99999999999,10\n",
                b"S1,T1,2026-12-07,1,99999999999999\n"):
        result = upload(client, header + row)
        assert result.status_code == 200 and result.get_json()["rows_rejected"] == 1
    for horizon in (-5, 0, 7, 53):
        response = client.post("/api/v1/forecasts/runs", json={"horizon_weeks": horizon})
        assert response.status_code == 400
    db.session.add(ReplenishmentRec(rec_id="r1", sku_id="S1", store_id="T1", reorder_point=1,
                                    safety_stock=1, order_qty=6, order_value=60000,
                                    status="pending", drivers=[]))
    db.session.commit()
    response = client.post("/api/v1/recommendations/r1/decision",
                           json={"decision": "approve", "reason": {"a": 1}})
    assert response.status_code == 400
