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
from app.forecasting.artifacts import save_category_models


def generate_selected_forecasts(
    history,
    categories,
    promotions,
    holidays,
    horizon=8,
    include_comparison=False,
    model_directory=None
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

    # R-08: omit series with no observed sales week in the last eight weeks.
    last_seen = data.groupby(["sku_id", "store_id"])["week_start"].transform("max")
    data = data[last_seen > latest_week - pd.Timedelta(weeks=8)].copy()
    groups = data.groupby(["sku_id", "store_id"])
    if data.duplicated(["sku_id", "store_id", "week_start"]).any():
        raise ValueError("Duplicate historical weeks")

    established = []
    results = []
    evaluation = pd.DataFrame()
    comparison = pd.DataFrame()
    models = {}

    for key, group in groups:
        group = group.sort_values("week_start")

        if group["week_start"].duplicated().any():
            raise ValueError("Duplicate historical weeks")

        if len(group) >= 52:
            established.append(key)

    if model_directory is not None:
        models = train_category_models(data, categories)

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
            mature, horizon, as_of=latest_week
        )

        selected_models = {}

        if groups.size().max() >= 61:
            evaluation, comparison = evaluate_models(
                mature,
                categories,
                promotions,
                holidays
            )

            if not evaluation.empty:
                selected_models = evaluation.set_index("category")["selected_model"].to_dict()

        ml_categories = {
            category
            for category, model in selected_models.items()
            if model == "lightgbm"
        }

        ml_history = mature[
            mature["category"].isin(ml_categories)
        ]

        ml_lookup = {}

        # Retrain on all available mature category series for the final run.
        if not ml_history.empty:
            if model_directory is None:
                models = train_category_models(data, categories)

            predictions = lightgbm_forecast(
                ml_history,
                models,
                categories,
                promotions,
                holidays,
                horizon,
                include_explanations=True,
                as_of=latest_week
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

    if model_directory is not None:
        save_category_models(model_directory, models, data, evaluation)

    forecasts = pd.DataFrame(results)

    expected = groups.ngroups * horizon

    if len(forecasts) != expected:
        raise ValueError("Incomplete forecast generation")

    if include_comparison:
        return forecasts, evaluation, comparison

    return forecasts, evaluation