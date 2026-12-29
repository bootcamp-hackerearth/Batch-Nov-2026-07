from datetime import date

import pandas as pd
import pytest

from app.extensions import db

from app.db_models import (
    SKU,
    Store,
    Forecast,
    ForecastRun
)

from app.forecasting.selection import (
    generate_selected_forecasts
)

from app.forecasting.driver_storage import (
    baseline_drivers
)


def make_history(weeks):
    return pd.DataFrame({
        "sku_id": ["P001"] * weeks,
        "store_id": ["S001"] * weeks,
        "week_start": pd.date_range(
            end="2026-12-21",
            periods=weeks,
            freq="W-MON"
        ),
        "units": [100] * weeks,
        "promo_flag": [0] * weeks,
        "holiday_flag": [0] * weeks
    })


@pytest.fixture
def saved_forecast(app):
    sku = SKU(
        sku_id="P001",
        product_name="Test Product",
        category="Grocery",
        case_pack=12,
        moq=24,
        lead_time_days=7,
        unit_cost=50
    )

    store = Store(
        store_id="S001",
        format="standard",
        region="Chennai"
    )

    run = ForecastRun(
        horizon_weeks=8,
        status="queued",
        active_slot=1
    )

    db.session.add_all([sku, store, run])
    db.session.flush()

    run.status = "completed"
    run.active_slot = None

    db.session.flush()

    forecast = Forecast(
        run_id=run.run_id,
        sku_id="P001",
        store_id="S001",
        week_start=date(2026, 12, 28),
        model="baseline",
        units=100,
        provisional=False,
        explanation=baseline_drivers()
    )

    db.session.add(forecast)
    db.session.commit()

    return forecast


def test_provisional_explanations():
    forecasts, _ = generate_selected_forecasts(
        make_history(4),
        {"P001": "Grocery"},
        [],
        set()
    )

    assert len(forecasts) == 8

    for explanation in forecasts["explanation"]:
        assert explanation["method"] == "provisional"
        assert len(explanation["drivers"]) == 3


def test_moving_average_explanations():
    forecasts, _ = generate_selected_forecasts(
        make_history(12),
        {"P001": "Grocery"},
        [],
        set()
    )

    for explanation in forecasts["explanation"]:
        assert explanation["method"] == "moving_average"


def test_seasonal_explanations():
    forecasts, _ = generate_selected_forecasts(
        make_history(52),
        {"P001": "Grocery"},
        [],
        set()
    )

    for explanation in forecasts["explanation"]:
        assert explanation["method"] == "seasonal_naive"


def test_explanation_persistence(saved_forecast):
    db.session.expire_all()

    row = Forecast.query.first()

    assert row.explanation is not None
    assert len(row.explanation["drivers"]) == 3


def test_default_api_is_lightweight(
    client, saved_forecast
):
    response = client.get(
        "/api/v1/forecasts?"
        "sku_id=P001&store_id=S001"
    )

    assert response.status_code == 200

    assert "explanation" not in response.get_json()[0]


def test_api_includes_explanation(
    client, saved_forecast
):
    response = client.get(
        "/api/v1/forecasts?"
        "sku_id=P001&store_id=S001"
        "&include_explanations=true"
    )

    assert response.status_code == 200

    result = response.get_json()[0]

    assert len(result["explanation"]["drivers"]) == 3


def test_forecast_run_filter(
    client, saved_forecast
):
    response = client.get(
        "/api/v1/forecasts?"
        "sku_id=P001&store_id=S001"
        f"&run_id={saved_forecast.run_id}"
    )

    assert response.status_code == 200
    assert len(response.get_json()) == 1


def test_unknown_run_filter(
    client, saved_forecast
):
    response = client.get(
        "/api/v1/forecasts?"
        "sku_id=P001&store_id=S001"
        "&run_id=unknown"
    )

    assert response.status_code == 200
    assert response.get_json() == []