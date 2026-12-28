import pandas as pd
import pytest

from app.forecasting.selection import (
    generate_selected_forecasts
)


def sample_history(weeks):
    return pd.DataFrame({
        "sku_id": ["P001"] * weeks,
        "store_id": ["S001"] * weeks,
        "week_start": pd.date_range(
            end="2026-12-21",
            periods=weeks,
            freq="W-MON"
        ),
        "units": [100] * weeks,
        "promo_flag": [False] * weeks,
        "holiday_flag": [False] * weeks
    })


def generate(history):
    return generate_selected_forecasts(
        history,
        {"P001": "Grocery"},
        [],
        set()
    )


def test_provisional_forecast():
    result, _ = generate(sample_history(4))

    assert len(result) == 8
    assert result["provisional"].all()
    assert (result["units"] == 80).all()


def test_moving_average():
    result, _ = generate(sample_history(12))

    assert len(result) == 8
    assert not result["provisional"].any()
    assert (result["units"] == 100).all()


def test_seasonal_forecast():
    result, _ = generate(sample_history(52))

    assert len(result) == 8
    assert (result["units"] == 100).all()


def test_selected_model():
    result, evaluation = generate(
        sample_history(164)
    )

    assert len(result) == 8
    assert len(evaluation) == 1
    assert (result["model"] == "baseline").all()


def test_future_dates():
    result, _ = generate(sample_history(4))

    assert result.iloc[0]["week_start"] == (
        pd.Timestamp("2026-12-28")
    )


def test_empty_history():
    with pytest.raises(ValueError):
        generate(sample_history(4).head(0))