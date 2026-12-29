import pandas as pd

from app.forecasting.features import FEATURE_COLUMNS


FEATURE_NAMES = {
    "lag_1": "Previous week demand",
    "lag_4": "Demand four weeks earlier",
    "lag_52": "Previous year seasonal demand",
    "rolling_mean_4": "Recent four-week average",
    "week_of_year": "Annual seasonality",
    "promo_flag": "Promotional activity",
    "holiday_flag": "Holiday influence"
}


def explain_lightgbm(model, features):
    frame = pd.DataFrame(
        [features],
        columns=FEATURE_COLUMNS
    )

    contributions = model.predict(
        frame,
        pred_contrib=True
    )[0]

    ranked = sorted(
        zip(FEATURE_COLUMNS, contributions[:-1]),
        key=lambda item: abs(item[1]),
        reverse=True
    )

    drivers = []

    for feature, contribution in ranked[:3]:
        drivers.append({
            "feature": feature,
            "description": FEATURE_NAMES[feature],
            "value": float(features[feature]),
            "contribution": round(float(contribution), 2)
        })

    return {
        "model": "lightgbm",
        "base_value": round(float(contributions[-1]), 2),
        "prediction": round(float(sum(contributions)), 2),
        "drivers": drivers
    }


def explain_baseline(provisional=False, moving_average=False):
    if provisional:
        return [
            "Insufficient historical sales",
            "Category-level demand reference",
            "Conservative demand factor of 0.8"
        ]

    if moving_average:
        return [
            "Recent four-week sales average",
            "Insufficient annual seasonal history",
            "SKU-store-specific demand"
        ]

    return [
        "Historical demand from 52 weeks earlier",
        "Four-week demand level relative to last year",
        "SKU-store-specific sales history"
    ]