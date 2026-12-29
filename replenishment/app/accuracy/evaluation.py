import pandas as pd

from app.forecasting.seasonal_naive import (
    seasonal_naive_forecast
)

from app.forecasting.lightgbm_model import (
    train_category_models,
    lightgbm_forecast
)


KEYS = ["sku_id", "store_id", "week_start"]
HOLDOUT_WEEKS = 8


def calculate_wape(actual, predicted):
    actual = pd.Series(actual, dtype=float).reset_index(drop=True)
    predicted = pd.Series(predicted, dtype=float).reset_index(drop=True)

    if len(actual) != len(predicted) or actual.empty:
        raise ValueError("Invalid evaluation data")

    if actual.isna().any() or predicted.isna().any():
        raise ValueError("Missing evaluation values")

    if (actual < 0).any() or (predicted < 0).any():
        raise ValueError("Negative evaluation values")

    total = actual.sum()

    if total == 0:
        return None

    error = (actual - predicted).abs().sum()

    return float(error / total * 100)


def select_model(baseline_wape, model_wape):
    if baseline_wape is None or model_wape is None:
        return "seasonal_naive"

    if model_wape < baseline_wape:
        return "lightgbm"

    return "seasonal_naive"


def split_history(history, holdout_weeks=HOLDOUT_WEEKS):
    if holdout_weeks < 1:
        raise ValueError("Holdout must be positive")

    data = history.copy()
    data["week_start"] = pd.to_datetime(data["week_start"])

    if data.empty:
        raise ValueError("No historical sales")

    latest_week = data["week_start"].max()

    cutoff = latest_week - pd.Timedelta(
        weeks=holdout_weeks
    )

    training = data[data["week_start"] <= cutoff].copy()

    holdout = data[data["week_start"] > cutoff].copy()

    return training, holdout


def evaluate_models(
    history,
    categories,
    promotions,
    holidays,
    holdout_weeks=HOLDOUT_WEEKS
):
    training, holdout = split_history(
        history, holdout_weeks
    )

    cutoff = training["week_start"].max()
    holdout_counts = holdout.groupby(["sku_id", "store_id"])["week_start"].nunique()

    eligible = []

    for key, group in training.groupby(
        ["sku_id", "store_id"]
    ):
        if (
            len(group) >= 53
            and group["week_start"].max() == cutoff
            and holdout_counts.get(key, 0) == holdout_weeks
        ):
            eligible.append(key)

    if not eligible:
        return pd.DataFrame(columns=["category", "records", "baseline_wape", "model_wape", "improvement_pct", "selected_model"]), pd.DataFrame()

    eligible_df = pd.DataFrame(
        eligible,
        columns=["sku_id", "store_id"]
    )

    training = training.merge(
        eligible_df,
        on=["sku_id", "store_id"]
    )

    holdout = holdout.merge(
        eligible_df,
        on=["sku_id", "store_id"]
    )

    baseline = seasonal_naive_forecast(
        training, horizon=holdout_weeks
    )

    models = train_category_models(
        training, categories
    )

    predictions = lightgbm_forecast(
        training,
        models,
        categories,
        promotions,
        holidays,
        horizon=holdout_weeks
    )

    actual = holdout[KEYS + ["units"]].rename(
        columns={"units": "actual_units"}
    )

    baseline = baseline[KEYS + ["units"]].rename(
        columns={"units": "baseline_units"}
    )

    predictions = predictions[KEYS + ["units"]].rename(
        columns={"units": "model_units"}
    )

    comparison = actual.merge(
        baseline,
        on=KEYS,
        validate="one_to_one"
    ).merge(
        predictions,
        on=KEYS,
        validate="one_to_one"
    )

    expected = len(eligible) * holdout_weeks

    if (
        len(actual) != expected
        or len(baseline) != expected
        or len(predictions) != expected
        or len(comparison) != expected
    ):
        raise ValueError("Incomplete holdout evaluation")

    comparison["category"] = (
        comparison["sku_id"].map(categories)
    )

    if comparison["category"].isna().any():
        raise ValueError("Missing category")

    results = []

    for category, group in comparison.groupby("category"):
        baseline_wape = calculate_wape(
            group["actual_units"],
            group["baseline_units"]
        )

        model_wape = calculate_wape(
            group["actual_units"],
            group["model_units"]
        )

        selected = select_model(
            baseline_wape, model_wape
        )

        improvement = None

        if baseline_wape is not None and baseline_wape > 0:
            if model_wape is not None:
                improvement = (
                    (baseline_wape - model_wape)
                    / baseline_wape * 100
                )

        results.append({
            "category": category,
            "records": len(group),
            "baseline_wape": baseline_wape,
            "model_wape": model_wape,
            "improvement_pct": improvement,
            "selected_model": selected
        })

    return pd.DataFrame(results), comparison