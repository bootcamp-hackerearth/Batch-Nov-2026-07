
import json
import hashlib
from pathlib import Path
from datetime import datetime, timedelta, timezone
from collections import defaultdict
from types import SimpleNamespace

import pandas as pd
from lightgbm import LGBMRegressor
from flask import current_app

from app.extensions import db
from app.models import SKU, SalesWeekly, SalesFeatures
from app.models.promotion import Promotion
from app.models.holiday import Holiday

from app.accuracy.wape import calculate_wape
from app.forecasting.baseline import calculate_baseline_forecast
from app.features.feature_generator import (
    calculate_promo_flag,
    calculate_holiday_flag
)


FEATURE_COLUMNS = [
    "lag_1w",
    "lag_4w",
    "lag_52w",
    "rolling_mean_4w",
    "week_of_year",
    "promo_flag",
    "holiday_flag"
]

TRAINING_WEEKS = 104
HOLDOUT_WEEKS = 8


def load_category_data(category):

    records = (
        db.session.query(SalesWeekly, SalesFeatures)
        .join(
            SalesFeatures,
            (SalesWeekly.sku_id == SalesFeatures.sku_id)
            & (SalesWeekly.store_id == SalesFeatures.store_id)
            & (SalesWeekly.week_start == SalesFeatures.week_start)
        )
        .join(
            SKU,
            SalesWeekly.sku_id == SKU.sku_id
        )
        .filter(SKU.category == category)
        .order_by(SalesWeekly.week_start)
        .all()
    )

    rows = []

    for sales, features in records:

        rows.append({
            "sku_id": sales.sku_id,
            "store_id": sales.store_id,
            "week_start": sales.week_start,
            "units": float(sales.units),
            "lag_1w": float(features.lag_1w),
            "lag_4w": float(features.lag_4w),
            "lag_52w": float(features.lag_52w),
            "rolling_mean_4w": float(
                features.rolling_mean_4w
            ),
            "week_of_year": features.week_of_year,
            "promo_flag": int(features.promo_flag),
            "holiday_flag": int(features.holiday_flag)
        })

    if not rows:
        raise ValueError(
            f"No sales features available for {category}"
        )

    return pd.DataFrame(rows)


def create_model():

    return LGBMRegressor(
        objective="regression",
        n_estimators=100,
        learning_rate=0.05,
        num_leaves=31,
        random_state=42,
        n_jobs=2,
        verbosity=-1
    )


def create_future_features(
    sku_id,
    store_id,
    target_week,
    sales_lookup,
    promotions,
    holidays
):

    record = SimpleNamespace(
        sku_id=sku_id,
        store_id=store_id,
        week_start=target_week
    )

    features = {
        "lag_1w": sales_lookup.get(
            target_week - timedelta(weeks=1), 0
        ),
        "lag_4w": sales_lookup.get(
            target_week - timedelta(weeks=4), 0
        ),
        "lag_52w": sales_lookup.get(
            target_week - timedelta(weeks=52), 0
        ),
        "rolling_mean_4w": sum(
            sales_lookup.get(
                target_week - timedelta(weeks=offset), 0
            )
            for offset in range(1, 5)
        ) / 4,
        "week_of_year": target_week.isocalendar()[1],
        "promo_flag": int(
            calculate_promo_flag(record, promotions)
        ),
        "holiday_flag": int(
            calculate_holiday_flag(record, holidays)
        )
    }

    return pd.DataFrame(
        [features],
        columns=FEATURE_COLUMNS
    )


def predict_future_weeks(
    model,
    sku_id,
    store_id,
    historical_sales,
    first_week,
    horizon_weeks,
    promotions,
    holidays
):

    sales_lookup = {
        record.week_start: float(record.units)
        for record in historical_sales
        if record.week_start < first_week
    }

    predictions = {}

    for offset in range(horizon_weeks):

        target_week = first_week + timedelta(
            weeks=offset
        )

        features = create_future_features(
            sku_id,
            store_id,
            target_week,
            sales_lookup,
            promotions,
            holidays
        )

        predicted_units = max(
            0.0,
            float(model.predict(features)[0])
        )

        predictions[target_week] = predicted_units

        # Use predictions for subsequent future lags
        sales_lookup[target_week] = predicted_units

    return predictions


def save_model_artifacts(
    category,
    model,
    metadata,
    run_id=None
):

    database_name = db.engine.url.database

    model_directory = (
        Path(current_app.root_path).parent
        / "model_artifacts"
        / database_name
    )

    # Separate artifacts for each forecast run
    if run_id is not None:
        model_directory = model_directory / run_id

    model_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    category_key = hashlib.sha256(
        category.encode("utf-8")
    ).hexdigest()[:16]

    model_path = (
        model_directory / f"{category_key}.txt"
    )

    metadata_path = (
        model_directory / f"{category_key}.json"
    )

    model.booster_.save_model(str(model_path))

    metadata["model_file"] = model_path.name

    with metadata_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(metadata, file, indent=4)

    return str(model_path)


def train_category_model(category, run_id=None):

    data = load_category_data(category)

    latest_week = max(data["week_start"])

    holdout_start = latest_week - timedelta(
        weeks=HOLDOUT_WEEKS - 1
    )

    training_start = holdout_start - timedelta(
        weeks=TRAINING_WEEKS
    )

    training_data = data[
        (data["week_start"] >= training_start)
        & (data["week_start"] < holdout_start)
    ]

    holdout_data = data[
        data["week_start"] >= holdout_start
    ]

    if (
        training_data["week_start"].nunique()
        != TRAINING_WEEKS
    ):
        raise ValueError(
            f"{category} requires 104 training weeks"
        )

    if (
        holdout_data["week_start"].nunique()
        != HOLDOUT_WEEKS
    ):
        raise ValueError(
            f"{category} requires 8 holdout weeks"
        )

    # Train using only pre-holdout data
    model = create_model()

    model.fit(
        training_data[FEATURE_COLUMNS],
        training_data["units"]
    )

    promotions = Promotion.query.all()
    holidays = Holiday.query.all()

    grouped_history = defaultdict(list)

    historical_data = data[
        data["week_start"] < holdout_start
    ]

    for row in historical_data.itertuples(index=False):

        grouped_history[
            (row.sku_id, row.store_id)
        ].append(
            SimpleNamespace(
                week_start=row.week_start,
                units=row.units
            )
        )

    actual_values = []
    baseline_values = []
    model_values = []

    for key, group in holdout_data.groupby(
        ["sku_id", "store_id"]
    ):

        sku_id, store_id = key

        history = grouped_history.get(key, [])

        minimum_history = current_app.config[
            "MIN_HISTORY_WEEKS"
        ]

        # Short-history products use provisional forecasts
        if len(history) < minimum_history:
            continue

        ml_predictions = predict_future_weeks(
            model,
            sku_id,
            store_id,
            history,
            holdout_start,
            HOLDOUT_WEEKS,
            promotions,
            holidays
        )

        baseline_history = list(history)
        baseline_predictions = {}

        for offset in range(HOLDOUT_WEEKS):

            target_week = holdout_start + timedelta(
                weeks=offset
            )

            prediction = max(
                0.0,
                calculate_baseline_forecast(
                    baseline_history,
                    target_week
                )
            )

            baseline_predictions[target_week] = prediction

            baseline_history.append(
                SimpleNamespace(
                    week_start=target_week,
                    units=prediction
                )
            )

        for row in group.itertuples(index=False):

            actual_values.append(row.units)

            baseline_values.append(
                baseline_predictions[row.week_start]
            )

            model_values.append(
                ml_predictions[row.week_start]
            )

    baseline_wape = calculate_wape(
        actual_values,
        baseline_values
    )

    model_wape = calculate_wape(
        actual_values,
        model_values
    )

    accepted = model_wape < baseline_wape

    selected_model = (
        "lightgbm" if accepted else "baseline"
    )

    # Retrain using the latest 104 weeks for deployment
    final_training_start = latest_week - timedelta(
        weeks=TRAINING_WEEKS - 1
    )

    final_training_data = data[
        data["week_start"] >= final_training_start
    ]

    final_model = create_model()

    final_model.fit(
        final_training_data[FEATURE_COLUMNS],
        final_training_data["units"]
    )

    metadata = {
        "run_id": run_id,
        "category": category,
        "trained_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "training_weeks": TRAINING_WEEKS,
        "holdout_weeks": HOLDOUT_WEEKS,
        "training_records": len(training_data),
        "final_training_records": len(
            final_training_data
        ),
        "records_evaluated": len(actual_values),
        "training_start": training_start.isoformat(),
        "holdout_start": holdout_start.isoformat(),
        "holdout_end": latest_week.isoformat(),
        "baseline_wape": baseline_wape,
        "model_wape": model_wape,
        "accepted": accepted,
        "selected_model": selected_model,
        "feature_columns": FEATURE_COLUMNS
    }

    save_model_artifacts(
        category,
        final_model,
        metadata,
        run_id
    )

    return final_model, metadata


def load_model_metadata(category, run_id):

    database_name = db.engine.url.database

    category_key = hashlib.sha256(
        category.encode("utf-8")
    ).hexdigest()[:16]

    metadata_path = (
        Path(current_app.root_path).parent
        / "model_artifacts"
        / database_name
        / run_id
        / f"{category_key}.json"
    )

    if not metadata_path.is_file():
        return None

    with metadata_path.open(
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)
