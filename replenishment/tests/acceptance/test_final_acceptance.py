from datetime import date, timedelta

from app.extensions import db

from app.db_models import (
    SKU,
    Store,
    SalesWeekly,
    Forecast,
    ForecastRun,
    ReplenishmentRec
)

from app.forecasting.engine import process_queued_run


def create_sample_data():

    sku = SKU(
        sku_id="T007",
        category="Grocery",
        case_pack=10,
        moq=20,
        lead_time_days=5,
        unit_cost=60.00
    )

    store = Store(
        store_id="TSTORE",
        format="standard",
        region="Tamil Nadu"
    )

    db.session.add_all([sku, store])
    db.session.commit()


def create_recommendation(status):

    recommendation = ReplenishmentRec(
        sku_id="T007",
        store_id="TSTORE",
        reorder_point=100.00,
        safety_stock=20.00,
        order_qty=100,
        order_value=6000.00,
        status=status,
        drivers=[
            "Expected demand",
            "Low inventory",
            "Safety stock"
        ]
    )

    db.session.add(recommendation)
    db.session.commit()

    return recommendation.rec_id


def test_t07_provisional_forecast(client):

    create_sample_data()

    start_date = date(2026, 11, 2)

    for week in range(5):

        sale = SalesWeekly(
            sku_id="T007",
            store_id="TSTORE",
            week_start=start_date + timedelta(weeks=week),
            units=100,
            net_sales=6000.00,
            promo_flag=False,
            holiday_flag=False
        )

        db.session.add(sale)

    db.session.commit()

    response = client.post(
        "/api/v1/forecasts/runs",
        json={"horizon_weeks": 8}
    )

    assert response.status_code == 202

    run_id = response.get_json()["run_id"]

    result = process_queued_run()

    assert result["status"] == "completed"
    assert result["records_created"] == 8

    run = db.session.get(ForecastRun, run_id)

    assert run.status == "completed"
    assert run.active_slot is None

    forecasts = Forecast.query.filter_by(
        run_id=run_id,
        sku_id="T007",
        store_id="TSTORE"
    ).all()

    assert len(forecasts) == 8

    for forecast in forecasts:

        assert forecast.provisional is True
        assert float(forecast.units) == 80.00

    response = client.get(
        "/api/v1/forecasts"
        "?sku_id=T007&store_id=TSTORE"
    )

    assert response.status_code == 200
    assert len(response.get_json()) == 8


def test_t08_reject_without_reason(client):

    create_sample_data()

    rec_id = create_recommendation("pending")

    response = client.post(
        f"/api/v1/recommendations/{rec_id}/decision",
        json={
            "decision": "reject",
            "reason": ""
        }
    )

    assert response.status_code == 400

    recommendation = db.session.get(
        ReplenishmentRec,
        rec_id
    )

    assert recommendation.status == "pending"


def test_t09_approve_already_approved(client):

    create_sample_data()

    rec_id = create_recommendation("approved")

    response = client.post(
        f"/api/v1/recommendations/{rec_id}/decision",
        json={
            "decision": "approve"
        }
    )

    assert response.status_code == 409

    recommendation = db.session.get(
        ReplenishmentRec,
        rec_id
    )

    assert recommendation.status == "approved"