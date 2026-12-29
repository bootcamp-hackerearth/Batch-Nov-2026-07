import pandas as pd
import pytest

from app.forecasting.features import (
    build_features,
    prepare_training_data
)


def sample_data():
    return pd.DataFrame({
        "sku_id": ["P001"] * 60,
        "store_id": ["S001"] * 60,
        "week_start": pd.date_range(
            "2025-01-06", periods=60, freq="W-MON"
        ),
        "units": list(range(1, 61)),
        "promo_flag": [False] * 60,
        "holiday_flag": [False] * 60
    })


def test_lag_1():
    result = build_features(sample_data())
    assert result.iloc[52]["lag_1"] == 52


def test_lag_4():
    result = build_features(sample_data())
    assert result.iloc[52]["lag_4"] == 49


def test_lag_52():
    result = build_features(sample_data())
    assert result.iloc[52]["lag_52"] == 1


def test_rolling_mean():
    result = build_features(sample_data())
    assert result.iloc[52]["rolling_mean_4"] == 50.5


def test_training_records():
    result = prepare_training_data(sample_data())
    assert len(result) == 60


def test_store_independence():
    first = sample_data()

    second = sample_data()
    second["store_id"] = "S002"
    second["units"] *= 2

    result = build_features(
        pd.concat([first, second], ignore_index=True)
    )

    store2 = result[result["store_id"] == "S002"]

    assert store2.iloc[52]["lag_1"] == 104


def test_no_target_leakage():
    original = sample_data()
    modified = original.copy()

    modified.loc[52, "units"] = 9999

    before = build_features(original)
    after = build_features(modified)

    assert (
        before.iloc[52]["rolling_mean_4"]
        == after.iloc[52]["rolling_mean_4"]
    )


def test_new_product():
    result = prepare_training_data(
        sample_data().head(4)
    )

    assert result.empty


def test_missing_week():
    data = sample_data().drop(index=10)

    result = build_features(data)
    assert result.iloc[0]["lag_52"] == 0
    row = result[result["week_start"] == sample_data().iloc[11]["week_start"]].iloc[0]
    assert row["lag_1"] == 0
    assert row["lag_4"] == 8
    assert row["rolling_mean_4"] == 6.75


def test_duplicate_week():
    data = sample_data()

    duplicate = pd.concat(
        [data, data.head(1)], ignore_index=True
    )

    with pytest.raises(ValueError, match="Duplicate"):
        build_features(duplicate)