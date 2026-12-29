import pandas as pd

from app.forecasting.provisional import (
    calculate_provisional_demand
)

from app.forecasting.seasonal_naive import (
    seasonal_naive_forecast
)

from app.forecasting.lightgbm_model import (
    train_category_models,
    lightgbm_forecast
)

from app.forecasting.driver_storage import (
    baseline_drivers
)

from app.accuracy.evaluation import evaluate_models


def generate_selected_forecasts(
    history,
    categories,
    promotions,
    holidays,
    horizon=8,
    include_comparison=False
):
    data = history.copy()

    if data.empty:
        raise ValueError("No sales history available")

    data["week_start"] = pd.to_datetime(
        data["week_start"]
    )

    data["category"] = data["sku_id"].map(categories)

    if data["category"].isna().any():
        raise ValueError("Missing product category")

    latest_week = data["week_start"].max()

    groups = data.groupby(["sku_id", "store_id"])

    established = []
    results = []
    evaluation = pd.DataFrame()
    comparison = pd.DataFrame()

    for key, group in groups:
        group = group.sort_values("week_start")

        if group["week_start"].duplicated().any():
            raise ValueError("Duplicate historical weeks")

        gaps = group["week_start"].diff().dropna()

        if (gaps != pd.Timedelta(weeks=1)).any():
            raise ValueError("Missing historical weeks")

        if group["week_start"].max() != latest_week:
            raise ValueError("Outdated sales history")

        if len(group) >= 52:
            established.append(key)

    if established:
        eligible = pd.DataFrame(
            established,
            columns=["sku_id", "store_id"]
        )

        mature = data.merge(
            eligible,
            on=["sku_id", "store_id"]
        )

        baseline = seasonal_naive_forecast(
            mature, horizon
        )

        selected_models = {}

        if groups.size().max() >= 61:
            evaluation, comparison = evaluate_models(
                mature,
                categories,
                promotions,
                holidays
            )

            selected_models = evaluation.set_index(
                "category"
            )["selected_model"].to_dict()

        ml_categories = {
            category
            for category, model in selected_models.items()
            if model == "lightgbm"
        }

        ml_history = mature[
            mature["category"].isin(ml_categories)
        ]

        ml_lookup = {}

        if not ml_history.empty:
            models = train_category_models(
                ml_history, categories
            )

            predictions = lightgbm_forecast(
                ml_history,
                models,
                categories,
                promotions,
                holidays,
                horizon,
                include_explanations=True
            )

            ml_lookup = {
                (
                    row.sku_id,
                    row.store_id,
                    row.week_start
                ): row
                for row in predictions.itertuples()
            }

        for row in baseline.itertuples():
            category = categories[row.sku_id]

            key = (
                row.sku_id,
                row.store_id,
                row.week_start
            )

            use_ml = (
                selected_models.get(category)
                == "lightgbm"
                and key in ml_lookup
            )

            if use_ml:
                prediction = ml_lookup[key]

                units = prediction.units
                model = "lgbm_v1"
                explanation = prediction.explanation

            else:
                units = row.units
                model = "baseline"
                explanation = baseline_drivers()

            results.append({
                "sku_id": row.sku_id,
                "store_id": row.store_id,
                "week_start": row.week_start,
                "units": units,
                "model": model,
                "provisional": False,
                "explanation": explanation
            })

    for (sku_id, store_id), group in groups:
        group = group.sort_values("week_start")

        if len(group) >= 52:
            continue

        provisional = len(group) < 8

        if provisional:
            category = categories[sku_id]

            peers = data[
                (data["category"] == category)
                & (data["store_id"] == store_id)
                & (data["sku_id"] != sku_id)
            ]

            if peers.empty:
                average = group["units"].mean()
            else:
                average = peers["units"].mean()

            demand = calculate_provisional_demand(
                float(average)
            )

        else:
            demand = round(
                float(group["units"].tail(4).mean()),
                2
            )

        explanation = baseline_drivers(
            provisional=provisional,
            moving_average=not provisional
        )

        for step in range(1, horizon + 1):
            results.append({
                "sku_id": sku_id,
                "store_id": store_id,
                "week_start": (
                    latest_week
                    + pd.Timedelta(weeks=step)
                ),
                "units": demand,
                "model": "baseline",
                "provisional": provisional,
                "explanation": explanation
            })

    forecasts = pd.DataFrame(results)

    expected = groups.ngroups * horizon

    if len(forecasts) != expected:
        raise ValueError("Incomplete forecast generation")

    if include_comparison:
        return forecasts, evaluation, comparison

    return forecasts, evaluation