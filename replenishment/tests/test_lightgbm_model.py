from datetime import date

import pandas as pd
import pytest

from app.forecasting.lightgbm_model import (
    train_category_models,
    lightgbm_forecast,
    calendar_flags
)


CATEGORIES = {
    "P001": "Grocery",
    "P002": "Snacks"
}


def sample_history():
    rows = []

    for sku in CATEGORIES:
        for store in ["S001", "S002"]:
            for index, week in enumerate(
                pd.date_range(
                    "2023-01-02",
                    periods=164,
                    freq="W-MON"
                )
            ):
                rows.append({
                    "sku_id": sku,
                    "store_id": store,
                    "week_start": week,
                    "units": 100 + index % 52,
                    "promo_flag": False,
                    "holiday_flag": False
                })

    return pd.DataFrame(rows)


@pytest.fixture(scope="module")
def trained_models():
    return train_category_models(
        sample_history(), CATEGORIES
    )


def test_category_models(trained_models):
    assert len(trained_models) == 2
    assert "Grocery" in trained_models
    assert "Snacks" in trained_models


def test_forecast_count(trained_models):
    result = lightgbm_forecast(
        sample_history(),
        trained_models,
        CATEGORIES,
        [],
        set()
    )

    assert len(result) == 32


def test_non_negative_predictions(trained_models):
    result = lightgbm_forecast(
        sample_history(),
        trained_models,
        CATEGORIES,
        [],
        set()
    )

    assert (result["units"] >= 0).all()


def test_future_dates(trained_models):
    history = sample_history()

    result = lightgbm_forecast(
        history,
        trained_models,
        CATEGORIES,
        [],
        set()
    )

    assert (
        result["week_start"].min()
        > history["week_start"].max()
    )


def test_new_product(trained_models):
    history = sample_history().head(4)

    result = lightgbm_forecast(
        history,
        trained_models,
        CATEGORIES,
        [],
        set()
    )

    assert result.empty


def test_calendar_flags():
    promotions = [
        (
            "P001", "S001",
            date(2026, 12, 21),
            date(2026, 12, 27)
        )
    ]

    holidays = {date(2026, 12, 25)}

    result = calendar_flags(
        "P001",
        "S001",
        date(2026, 12, 21),
        promotions,
        holidays
    )

    assert result == (1, 1)


def test_invalid_horizon(trained_models):
    with pytest.raises(ValueError):
        lightgbm_forecast(
            sample_history(),
            trained_models,
            CATEGORIES,
            [],
            set(),
            horizon=0
        )


def test_unique_forecasts(trained_models):
    result = lightgbm_forecast(
        sample_history(),
        trained_models,
        CATEGORIES,
        [],
        set()
    )

    assert not result.duplicated([
        "sku_id",
        "store_id",
        "week_start"
    ]).any()