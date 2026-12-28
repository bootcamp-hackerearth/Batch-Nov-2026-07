import pandas as pd
import pytest

from lightgbm import LGBMRegressor

from app.forecasting.features import FEATURE_COLUMNS

from app.forecasting.explanations import (
    explain_lightgbm,
    explain_baseline
)


def test_lightgbm_explanation():
    data = pd.DataFrame({
        feature: list(range(100))
        for feature in FEATURE_COLUMNS
    })

    target = list(range(100))

    model = LGBMRegressor(
        n_estimators=20,
        verbosity=-1,
        n_jobs=1
    )

    model.fit(data, target)

    features = data.iloc[50].to_dict()

    result = explain_lightgbm(model, features)

    assert len(result["drivers"]) == 3

    expected = model.predict(
        data.iloc[[50]]
    )[0]

    assert result["prediction"] == pytest.approx(
        expected, abs=0.01
    )


def test_baseline_explanation():
    assert len(explain_baseline()) == 3


def test_provisional_explanation():
    result = explain_baseline(provisional=True)

    assert len(result) == 3
    assert "0.8" in result[-1]


def test_moving_average_explanation():
    result = explain_baseline(moving_average=True)

    assert len(result) == 3