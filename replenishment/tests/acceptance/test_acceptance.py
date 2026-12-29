"""TDD section 17, scenarios T-01 to T-09. API scenarios run on MySQL."""
from decimal import Decimal

from app.db.models import Forecast, ReplenishmentRec, SalesWeekly
from app.extensions import database as db
from app.services.accuracy_service import calculate_wape
from app.services.recommendation_service import (
    calculate_order_quantity, calculate_reorder_point,
    calculate_safety_stock, determine_recommendation_status,
)
from tests.test_mysql_regressions import client, upload  # noqa: F401

HEADER = b"sku_id,store_id,sale_date,units,net_sales\n"


def add_rec(status):
    db.session.add(ReplenishmentRec(
        rec_id="r1", sku_id="S1", store_id="T1", reorder_point=1, safety_stock=1,
        order_qty=6, order_value=60000, status=status, drivers=[]))
    db.session.commit()


def decide(client, body):
    return client.post("/api/v1/recommendations/r1/decision", json=body)


def test_t01_negative_units_rejected(client):
    result = upload(client, HEADER + b"S1,T1,2026-12-07,-3,30\n").get_json()
    assert result["rows_loaded"] == 0
    assert "negative units" in result["reasons"][0].lower()


def test_t02_safety_stock():
    safety = calculate_safety_stock(4, 5)
    assert safety == 14.76
    assert calculate_reorder_point(560, safety, 5) == 64.76


def test_t03_case_pack_rounding():
    assert calculate_order_quantity(23, 0, 6) == 24


def test_t04_threshold_boundary():
    assert determine_recommendation_status(Decimal("50000.00")) == "auto_approved"


def test_t05_above_threshold():
    assert determine_recommendation_status(Decimal("50001.00")) == "pending"


def test_t06_wape():
    assert round(calculate_wape([10, 12], [9, 15]), 1) == 18.2


def test_t07_new_product(client):
    rows = b"".join(
        f"S1,T1,2026-11-{day:02d},10,100\n".encode() for day in (2, 9, 16, 23, 30))
    upload(client, HEADER + rows)
    client.post("/api/v1/forecasts/runs", json={"horizon_weeks": 8})
    forecasts = db.session.query(Forecast).all()
    assert len(forecasts) == 8
    assert all(f.provisional and f.units == Decimal("8.00") for f in forecasts)


def test_t08_reject_without_reason(client):
    add_rec("pending")
    assert decide(client, {"decision": "reject", "reason": ""}).status_code == 400
    assert db.session.get(ReplenishmentRec, "r1").status == "pending"


def test_t09_already_decided(client):
    add_rec("approved")
    assert decide(client, {"decision": "approve"}).status_code == 409
    assert db.session.get(ReplenishmentRec, "r1").status == "approved"
