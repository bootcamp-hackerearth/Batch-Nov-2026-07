import pandas as pd
import pytest

from app.accuracy.evaluation import (
    calculate_wape,
    select_model,
    split_history,
    evaluate_models
)


def test_wape():
    result = calculate_wape(
        [100, 200, 300],
        [120, 180, 270]
    )

    assert result == pytest.approx(11.6666667)


def test_perfect_forecast():
    assert calculate_wape(
        [100, 200], [100, 200]
    ) == 0


def test_zero_actual():
    assert calculate_wape(
        [0, 0], [10, 20]
    ) is None


def test_invalid_lengths():
    with pytest.raises(ValueError):
        calculate_wape([100, 200], [100])


def test_negative_values():
    with pytest.raises(ValueError):
        calculate_wape([100], [-10])


def test_select_lightgbm():
    assert select_model(20, 10) == "lightgbm"


def test_select_baseline():
    assert select_model(10, 20) == "seasonal_naive"


def test_equal_accuracy():
    assert select_model(10, 10) == "seasonal_naive"


def test_undefined_wape():
    assert select_model(None, None) == "seasonal_naive"


def sample_history():
    return pd.DataFrame({
        "sku_id": ["P001"] * 164,
        "store_id": ["S001"] * 164,
        "week_start": pd.date_range(
            "2023-01-02",
            periods=164,
            freq="W-MON"
        ),
        "units": [
            100 + index % 52
            for index in range(164)
        ],
        "promo_flag": [False] * 164,
        "holiday_flag": [False] * 164
    })


def test_holdout_split():
    training, holdout = split_history(
        sample_history()
    )

    assert len(training) == 156
    assert len(holdout) == 8


def test_no_holdout_overlap():
    training, holdout = split_history(
        sample_history()
    )

    assert (
        training["week_start"].max()
        < holdout["week_start"].min()
    )


def test_complete_evaluation():
    results, comparison = evaluate_models(
        sample_history(),
        {"P001": "Grocery"},
        [],
        set()
    )

    assert len(results) == 1
    assert len(comparison) == 8
    assert results.iloc[0]["baseline_wape"] == 0

    assert (
        results.iloc[0]["selected_model"]
        == "seasonal_naive"
    )