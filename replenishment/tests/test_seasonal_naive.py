import pandas as pd
import pytest

from app.forecasting.seasonal_naive import (
    seasonal_naive_forecast
)


def sample_history(weeks=60):
    return pd.DataFrame({
        "sku_id": ["P001"] * weeks,
        "store_id": ["S001"] * weeks,
        "week_start": pd.date_range(
            "2025-01-06",
            periods=weeks,
            freq="W-MON"
        ),
        "units": list(range(1, weeks + 1))
    })


def test_forecast_horizon():
    result = seasonal_naive_forecast(sample_history())

    assert len(result) == 8


def test_seasonal_prediction():
    result = seasonal_naive_forecast(sample_history())

    assert result.iloc[0]["units"] == 81
    assert result.iloc[1]["units"] == 86


def test_future_week():
    history = sample_history()
    result = seasonal_naive_forecast(history)

    expected = (
        history["week_start"].max()
        + pd.Timedelta(weeks=1)
    )

    assert result.iloc[0]["week_start"] == expected


def test_new_product():
    result = seasonal_naive_forecast(sample_history(4))

    assert result.empty


def test_store_independence():
    first = sample_history()

    second = sample_history()
    second["store_id"] = "S002"
    second["units"] *= 2

    result = seasonal_naive_forecast(
        pd.concat([first, second], ignore_index=True)
    )

    assert len(result) == 16

    store2 = result[result["store_id"] == "S002"]

    assert store2.iloc[0]["units"] == 162


def test_invalid_horizon():
    with pytest.raises(ValueError):
        seasonal_naive_forecast(
            sample_history(), horizon=0
        )


def test_duplicate_history():
    history = sample_history()

    history = pd.concat(
        [history, history.head(1)],
        ignore_index=True
    )

    with pytest.raises(ValueError, match="Duplicate"):
        seasonal_naive_forecast(history)