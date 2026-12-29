"""Tests for forecast accuracy calculations."""

from datetime import date
from decimal import Decimal

import pytest

from app import create_app
from app.db.models import ForecastRun, Sku, Store, Forecast, SalesWeekly
from app.extensions import database
from app.services.accuracy_service import get_accuracy


@pytest.fixture
def client(monkeypatch):
    """Create a Flask test client with a temporary SQLite database."""

    monkeypatch.setenv("DATABASE_URL", "sqlite://")

    app = create_app()
    app.config["TESTING"] = True

    with app.app_context():
        database.create_all()

        with app.test_client() as client:
            yield client

        database.session.remove()
        database.drop_all()


def test_wape_calculation(client):
    """WAPE should be calculated correctly for baseline and LightGBM."""

    database.session.add(Sku(
        sku_id="SKU001",
        category="Food",
        case_pack=10,
        moq=10,
        lead_time_days=7,
        unit_cost=Decimal("5.00"),
    ))

    database.session.add(Store(
        store_id="STORE001",
        format="standard",
        region="South",
    ))

    run = ForecastRun(
        run_id="11111111-1111-1111-1111-111111111111",
        horizon_weeks=8,
        status="completed",
    )

    database.session.add(run)

    database.session.add(SalesWeekly(
        sku_id="SKU001",
        store_id="STORE001",
        week_start=date(2026, 12, 7),
        units=100,
        net_sales=Decimal("500.00"),
        promo_flag=False,
        holiday_flag=False,
    ))

    database.session.add_all([
        Forecast(
            run_id=run.run_id,
            sku_id="SKU001",
            store_id="STORE001",
            week_start=date(2026, 12, 7),
            model="baseline",
            units=Decimal("80.00"),
            provisional=False,
            is_holdout=True,
        ),
        Forecast(
            run_id=run.run_id,
            sku_id="SKU001",
            store_id="STORE001",
            week_start=date(2026, 12, 7),
            model="lgbm_v1",
            units=Decimal("90.00"),
            provisional=False,
            is_holdout=True,
        ),
    ])

    database.session.commit()

    results = get_accuracy()

    assert len(results) == 1
    assert results[0]["category"] == "Food"
    assert results[0]["baseline_wape"] == 20.0
    assert results[0]["model"] == "lgbm_v1"
    assert results[0]["model_wape"] == 10.0
    assert results[0]["accepted"] is True