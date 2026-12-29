import math

from app.forecasting.explanations import (
    FEATURE_NAMES,
    explain_baseline
)

from app.forecasting.features import FEATURE_COLUMNS


def serialize_contributions(features, contributions):
    if len(contributions) != len(FEATURE_COLUMNS) + 1:
        raise ValueError("Invalid contribution count")

    values = [float(value) for value in contributions]

    if not all(math.isfinite(value) for value in values):
        raise ValueError("Invalid feature contribution")

    ranked = sorted(
        zip(FEATURE_COLUMNS, values[:-1]),
        key=lambda item: abs(item[1]),
        reverse=True
    )

    return {
        "method": "lightgbm_contribution",
        "base_value": round(values[-1], 4),
        "raw_prediction": round(sum(values), 4),
        "drivers": [
            {
                "feature": feature,
                "description": FEATURE_NAMES[feature],
                "value": float(features[feature]),
                "contribution": round(contribution, 4)
            }
            for feature, contribution in ranked[:3]
        ]
    }


def baseline_drivers(
    provisional=False,
    moving_average=False
):
    return {
        "method": (
            "provisional"
            if provisional
            else "moving_average"
            if moving_average
            else "seasonal_naive"
        ),
        "drivers": [
            {"description": description}
            for description in explain_baseline(
                provisional=provisional,
                moving_average=moving_average
            )
        ]
    }