"""Regressions that must be checked on real MySQL."""
from io import BytesIO

import pytest

from app import create_app
from app.db.models import ForecastRun, ReplenishmentRec, SalesWeekly, Sku, Store
from app.extensions import database as db
from app.services.recommendation_service import calculate_order_quantity

CSV = b"sku_id,store_id,sale_date,units,net_sales\nS1,T1,2026-12-07,10,100\n"


@pytest.fixture
def client(mysql_engine, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", mysql_engine.url.render_as_string(hide_password=False))
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()
        db.session.add_all([
            Sku(sku_id="S1", category="Food", case_pack=6, moq=0, lead_time_days=5, unit_cost=10),
            Store(store_id="T1", format="standard", region="South"),
        ])
        db.session.commit()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def upload(client, body):
    return client.post("/api/v1/sales/import", data={"file": (BytesIO(body), "a.csv")})


def test_reimport_does_not_double_and_runs_can_repeat(client):
    upload(client, CSV)
    upload(client, CSV)
    assert db.session.query(SalesWeekly).one().units == 10
    for _ in range(2):
        assert client.post("/api/v1/forecasts/runs", json={"horizon_weeks": 8}).status_code == 202
    assert {r.status for r in db.session.query(ForecastRun)} == {"completed"}


def test_bad_files_are_not_server_errors(client):
    result = upload(client, CSV.replace(b"S1,", b"NOPE,"))
    assert result.status_code == 200 and result.get_json()["rows_rejected"] == 1
    assert upload(client, b"\xff\xfe\xff").status_code == 400


def test_decision_accepts_tdd_body_and_rejects_bad_input(client):
    db.session.add(ReplenishmentRec(rec_id="r1", sku_id="S1", store_id="T1", reorder_point=1,
                                    safety_stock=1, order_qty=6, order_value=60000,
                                    status="pending", drivers=[]))
    db.session.commit()
    url = "/api/v1/recommendations/r1/decision"
    for bad in ([1], {"decision": ["approve"]}, {"decision": "reject", "reason": "  "}):
        assert client.post(url, json=bad).status_code == 400
    assert client.post(url, json={"decision": "approve"}).status_code == 200


def test_fractional_quantity_rounds_up():
    assert calculate_order_quantity(24.5, 0, 6) == 30
