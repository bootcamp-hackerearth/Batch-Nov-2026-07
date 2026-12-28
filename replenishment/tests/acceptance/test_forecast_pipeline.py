
import uuid
from datetime import date, timedelta

import pytest

from app import create_app
from app.extensions import db
from app.models import (
    SKU,
    Store,
    SalesWeekly,
    SalesFeatures,
    Forecast,
    ForecastRun
)
from app.forecasting.pipeline import execute_forecast_run


@pytest.fixture
def forecast_app():

    app = create_app()

    with app.app_context():

        assert db.engine.url.database == "replenishment_schema_test"

        sku_id = "TEST-FC-SKU"
        store_id = "TEST-FC-STORE"
        run_id = str(uuid.uuid4())

        sku = SKU(
            sku_id=sku_id,
            category="ForecastTest",
            case_pack=6,
            moq=0,
            lead_time_days=5,
            unit_cost=50
        )

        store = Store(
            store_id=store_id,
            format="standard",
            region="South"
        )

        db.session.add_all([sku, store])
        db.session.commit()

        # Create 56 weeks of historical sales
        start_week = date(2025, 12, 1)

        for offset in range(57):

            db.session.add(
                SalesWeekly(
                    sku_id=sku_id,
                    store_id=store_id,
                    week_start=start_week + timedelta(weeks=offset),
                    units=100,
                    net_sales=5000,
                    promo_flag=False,
                    holiday_flag=False
                )
            )

        db.session.commit()

        try:
            yield app, sku_id, store_id, run_id

        finally:
            db.session.rollback()

            Forecast.query.filter_by(
                run_id=run_id
            ).delete()

            ForecastRun.query.filter_by(
                run_id=run_id
            ).delete()

            SalesFeatures.query.filter_by(
                sku_id=sku_id,
                store_id=store_id
            ).delete()

            SalesWeekly.query.filter_by(
                sku_id=sku_id,
                store_id=store_id
            ).delete()

            SKU.query.filter_by(sku_id=sku_id).delete()
            Store.query.filter_by(store_id=store_id).delete()

            db.session.commit()


def test_forecast_execution(forecast_app):

    app, sku_id, store_id, run_id = forecast_app

    run = ForecastRun(
        run_id=run_id,
        status="queued",
        horizon_weeks=8
    )

    db.session.add(run)
    db.session.commit()

    execute_forecast_run(run_id)

    run = db.session.get(ForecastRun, run_id)

    assert run.status == "completed"

    forecasts = Forecast.query.filter_by(
        run_id=run_id,
        sku_id=sku_id,
        store_id=store_id
    ).order_by(Forecast.week_start).all()

    assert len(forecasts) == 8

    for forecast in forecasts:
        assert forecast.model == "baseline"
        assert float(forecast.units) == 100.0
        assert forecast.provisional is False
        assert forecast.week_start.weekday() == 0

    client = app.test_client()

    response = client.get(
        f"/api/v1/forecasts?sku_id={sku_id}&store_id={store_id}"
    )

    assert response.status_code == 200
    assert len(response.get_json()) == 8


def test_invalid_forecast_horizon(forecast_app):

    app, _, _, _ = forecast_app

    client = app.test_client()

    response = client.post(
        "/api/v1/forecasts/runs",
        json={"horizon_weeks": 12}
    )

    assert response.status_code == 400


def test_unknown_forecast_run(forecast_app):

    app, _, _, _ = forecast_app

    client = app.test_client()

    response = client.get(
        "/api/v1/forecasts/runs/unknown-run"
    )

    assert response.status_code == 404
