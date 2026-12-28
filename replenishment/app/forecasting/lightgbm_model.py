from datetime import timedelta

import pandas as pd
from lightgbm import LGBMRegressor

from app.db_models import SKU, Promotion, Holiday
from app.forecasting.features import (
    FEATURE_COLUMNS,
    prepare_training_data
)


TRAINING_WEEKS = 104
MIN_HISTORY = 52
RANDOM_SEED = 42


def load_categories():
    return {
        sku.sku_id: sku.category
        for sku in SKU.query.all()
    }


def load_calendar():
    promotions = [
        (
            p.sku_id,
            p.store_id,
            p.start_date,
            p.end_date
        )
        for p in Promotion.query.all()
    ]

    holidays = {
        h.holiday_date
        for h in Holiday.query.all()
    }

    return promotions, holidays


def calendar_flags(
    sku_id, store_id, week_start,
    promotions, holidays
):
    start = pd.Timestamp(week_start).date()
    end = start + timedelta(days=6)

    promo_flag = any(
        sku == sku_id
        and store == store_id
        and promo_start <= end
        and promo_end >= start
        for sku, store, promo_start, promo_end
        in promotions
    )

    holiday_flag = any(
        start <= holiday <= end
        for holiday in holidays
    )

    return int(promo_flag), int(holiday_flag)


def train_category_models(history, categories):
    training = prepare_training_data(history)

    training["category"] = (
        training["sku_id"].map(categories)
    )

    if training["category"].isna().any():
        raise ValueError("Missing product category")

    models = {}

    for category, group in training.groupby("category"):
        latest_week = group["week_start"].max()

        cutoff = latest_week - timedelta(
            weeks=TRAINING_WEEKS - 1
        )

        group = group[
            group["week_start"] >= cutoff
        ]

        if group.empty:
            continue

        model = LGBMRegressor(
            objective="regression",
            n_estimators=150,
            learning_rate=0.05,
            num_leaves=31,
            max_depth=6,
            min_child_samples=10,
            random_state=RANDOM_SEED,
            n_jobs=1,
            verbosity=-1
        )

        model.fit(
            group[FEATURE_COLUMNS],
            group["units"]
        )

        models[category] = model

    return models


def lightgbm_forecast(
    history,
    models,
    categories,
    promotions,
    holidays,
    horizon=8
):
    if horizon < 1:
        raise ValueError("Horizon must be positive")

    data = history.copy()
    data["week_start"] = pd.to_datetime(
        data["week_start"]
    )

    results = []

    for (sku_id, store_id), group in data.groupby(
        ["sku_id", "store_id"]
    ):
        group = group.sort_values("week_start")

        if len(group) < MIN_HISTORY:
            continue

        category = categories.get(sku_id)
        model = models.get(category)

        if model is None:
            continue

        sales = dict(zip(
            group["week_start"],
            group["units"]
        ))

        last_week = group["week_start"].max()

        for step in range(1, horizon + 1):
            week = last_week + timedelta(weeks=step)

            def lag(number):
                reference = week - timedelta(
                    weeks=number
                )

                if reference not in sales:
                    raise ValueError(
                        f"Missing lag {number} for "
                        f"{sku_id}/{store_id}"
                    )

                return sales[reference]

            promo, holiday = calendar_flags(
                sku_id,
                store_id,
                week,
                promotions,
                holidays
            )

            features = pd.DataFrame([{
                "lag_1": lag(1),
                "lag_4": lag(4),
                "lag_52": lag(52),
                "rolling_mean_4": sum(
                    lag(i) for i in range(1, 5)
                ) / 4,
                "week_of_year": week.isocalendar().week,
                "promo_flag": promo,
                "holiday_flag": holiday
            }])

            prediction = model.predict(
                features[FEATURE_COLUMNS]
            )[0]

            units = max(0, round(float(prediction)))

            # Use predictions for future lag features.
            sales[week] = units

            results.append({
                "sku_id": sku_id,
                "store_id": store_id,
                "week_start": week,
                "units": units,
                "model": "lightgbm"
            })

    return pd.DataFrame(
        results,
        columns=[
            "sku_id", "store_id", "week_start",
            "units", "model"
        ]
    )