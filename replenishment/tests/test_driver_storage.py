import pytest

from app.forecasting.features import FEATURE_COLUMNS

from app.forecasting.driver_storage import (
    serialize_contributions,
    baseline_drivers
)


def sample_features():
    return {
        feature: 10
        for feature in FEATURE_COLUMNS
    }


def test_three_drivers():
    result = serialize_contributions(
        sample_features(),
        [10, 20, -30, 5, 2, 1, 0, 100]
    )

    assert len(result["drivers"]) == 3


def test_driver_ranking():
    result = serialize_contributions(
        sample_features(),
        [10, 20, -30, 5, 2, 1, 0, 100]
    )

    assert result["drivers"][0]["feature"] == "lag_52"
    assert result["drivers"][0]["contribution"] == -30


def test_prediction_reconstruction():
    result = serialize_contributions(
        sample_features(),
        [10, 20, -30, 5, 2, 1, 0, 100]
    )

    assert result["raw_prediction"] == 108


def test_invalid_contribution_count():
    with pytest.raises(ValueError):
        serialize_contributions(
            sample_features(),
            [1, 2]
        )


def test_invalid_contribution_value():
    with pytest.raises(ValueError):
        serialize_contributions(
            sample_features(),
            [10, 20, float("nan"), 5, 2, 1, 0, 100]
        )


def test_seasonal_drivers():
    result = baseline_drivers()

    assert result["method"] == "seasonal_naive"
    assert len(result["drivers"]) == 3


def test_provisional_drivers():
    result = baseline_drivers(provisional=True)

    assert result["method"] == "provisional"
    assert len(result["drivers"]) == 3


def test_moving_average_drivers():
    result = baseline_drivers(moving_average=True)

    assert result["method"] == "moving_average"
    assert len(result["drivers"]) == 3