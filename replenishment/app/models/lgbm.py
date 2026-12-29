"""F-04: one LightGBM regressor per category."""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import lightgbm as lgb
import numpy as np

from app.features.features import WEEK, build_features

FEATURES = ["lag_1w", "lag_4w", "lag_52w", "rolling_mean_4w",
            "week_of_year", "promo_flag", "holiday_flag"]
MIN_ROWS = 20
PARAMS = {"objective": "regression_l1", "learning_rate": 0.05, "num_leaves": 15,
          "min_data_in_leaf": 10, "seed": 42, "deterministic": True,
          "num_threads": 1, "verbosity": -1}


def train(history, promotions, holidays, end):
    """history: {key: {week: units}}, key = (sku_id, store_id). Uses 104 weeks up to `end`."""
    x, y = [], []
    for (sku_id, _), series in history.items():
        known = {w: u for w, u in series.items() if w <= end}
        if not known:
            continue
        known.setdefault(end, 0)
        # the first 4 weeks have no complete lags, so they are not training rows
        for row in build_features(known, promotions.get(sku_id, ()), holidays)[4:]:
            if row["week_start"] > end - 104 * WEEK:
                x.append([row[name] for name in FEATURES])
                y.append(row["units"])
    if len(y) < MIN_ROWS:
        return None
    return lgb.train(PARAMS, lgb.Dataset(np.array(x, float), np.array(y, float)), 200)


def predict(model, series, promotions, holidays, origin, horizon):
    """One week at a time, so each prediction becomes the next week's lag."""
    known = {w: u for w, u in series.items() if w <= origin}
    known.setdefault(origin, 0)
    result = {}
    for step in range(1, horizon + 1):
        target = origin + step * WEEK
        known[target] = 0
        row = build_features(known, promotions, holidays)[-1]
        units = model.predict(np.array([[row[n] for n in FEATURES]], float))[0]
        known[target] = result[target] = round(max(0.0, float(units)), 2)
    return result


def save(model, run_id, category, train_end):
    """Model file plus training date and feature list."""
    folder = Path(os.getenv("MODEL_DIR", "models_store")) / run_id
    folder.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9_-]", "_", category)
    (folder / f"lgbm_{name}.txt").write_text(model.model_to_string(), encoding="utf-8")
    (folder / f"lgbm_{name}.json").write_text(json.dumps({
        "category": category, "features": FEATURES,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "train_end_week": train_end.isoformat()}), encoding="utf-8")
