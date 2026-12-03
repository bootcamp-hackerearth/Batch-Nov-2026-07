#Machine learning forecast (F-04): one LightGBM regressor per category
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import joblib
import numpy as np
from lightgbm import LGBMRegressor

from app.features.features import FEATURE_COLUMNS, FeatureBuilder, FeatureRow, Promotion

TRAIN_WEEKS = 104   # F-04: train on the last 104 weeks
WARMUP_WEEKS = 4    # skip each SKU-store's first 4 weeks: their lags are unknown, not zero

DEFAULT_PARAMS = dict(
    n_estimators=200, learning_rate=0.05, num_leaves=15, min_child_samples=5,
    random_state=42, n_jobs=1, deterministic=True, force_row_wise=True, verbose=-1,
)


def _matrix(rows: Sequence[FeatureRow]) -> np.ndarray:
    return np.array([[getattr(r, c) for c in FEATURE_COLUMNS] for r in rows], dtype=float)


class LightGBMForecaster:
    """One model for one category. Training metadata travels with the model."""

    def __init__(self, category: str, params: Optional[dict] = None):
        self._category = category
        self._model = LGBMRegressor(**(params or DEFAULT_PARAMS))
        self._trained_on: Optional[date] = None
        self._n_rows = 0

    # read-only views (encapsulation): callers cannot overwrite these
    @property
    def category(self) -> str:
        return self._category

    @property
    def name(self) -> str:
        return f"lgbm_{self._category}"      # value stored in forecast.model

    @property
    def feature_list(self) -> Tuple[str, ...]:
        return FEATURE_COLUMNS

    @property
    def trained_on(self) -> Optional[date]:
        return self._trained_on

    @property
    def n_rows(self) -> int:
        return self._n_rows

    @property
    def is_trained(self) -> bool:
        return self._trained_on is not None

    def train(self, rows: Sequence[FeatureRow], targets: Sequence[float],
              trained_on: Optional[date] = None) -> "LightGBMForecaster":
        if len(rows) == 0 or len(rows) != len(targets):
            raise ValueError("rows and targets must be non-empty and the same length")
        self._model.fit(_matrix(rows), np.array(targets, dtype=float))
        self._trained_on = trained_on or date.today()
        self._n_rows = len(rows)
        return self

    def predict(self, rows: Sequence[FeatureRow]) -> List[float]:
        """Predicted units per row; never below 0."""
        if not self.is_trained:
            raise RuntimeError("model is not trained yet")
        if len(rows) == 0:
            return []
        return [max(0.0, float(p)) for p in self._model.predict(_matrix(rows))]

    def save(self, directory) -> Path:
        """Save model, training date and feature list together in one file."""
        if not self.is_trained:
            raise RuntimeError("model is not trained yet")
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{self.name}.joblib"
        joblib.dump({
            "model": self._model,
            "category": self._category,
            "trained_on": self._trained_on,
            "feature_list": list(self.feature_list),
            "n_rows": self._n_rows,
        }, path)
        return path

    @classmethod
    def load(cls, path) -> "LightGBMForecaster":
        """Load a file written by save(). Only load files you created yourself."""
        bundle = joblib.load(path)
        if tuple(bundle["feature_list"]) != FEATURE_COLUMNS:
            raise ValueError("saved model uses a different feature list")
        obj = cls(bundle["category"])
        obj._model = bundle["model"]
        obj._trained_on = bundle["trained_on"]
        obj._n_rows = bundle["n_rows"]
        return obj


def training_data(builder: FeatureBuilder, weekly_units: Mapping[Tuple[str, str, date], float],
                  sku_stores: Iterable[Tuple[str, str]], last_week: date,
                  train_weeks: int = TRAIN_WEEKS) -> Tuple[List[FeatureRow], List[float]]:
    """Feature rows and target units for the last train_weeks weeks up to last_week."""
    earliest = last_week - timedelta(weeks=train_weeks - 1)
    rows, targets = [], []
    for sku_id, store_id in sku_stores:
        weeks = sorted(w for (s, st, w) in weekly_units if s == sku_id and st == store_id)
        if not weeks:
            continue
        start = max(earliest, weeks[0] + timedelta(weeks=WARMUP_WEEKS))
        week = start
        while week <= last_week:
            rows.append(builder.build(sku_id, store_id, week))
            targets.append(weekly_units.get((sku_id, store_id, week), 0))
            week += timedelta(weeks=1)
    return rows, targets


def forecast_horizon(forecaster: LightGBMForecaster,
                     weekly_units: Mapping[Tuple[str, str, date], float],
                     sku_stores: Sequence[Tuple[str, str]], first_week: date, horizon_weeks: int,
                     promotions: Iterable[Promotion] = (),
                     holidays: Iterable[date] = ()) -> Dict[Tuple[str, str, date], float]:
    """Forecast week by week; each predicted week becomes history for the next one."""
    promotions, holidays = tuple(promotions), frozenset(holidays)
    history = dict(weekly_units)
    forecasts: Dict[Tuple[str, str, date], float] = {}
    for step in range(horizon_weeks):
        week = first_week + timedelta(weeks=step)
        builder = FeatureBuilder(history, promotions, holidays)
        rows = [builder.build(sku, store, week) for sku, store in sku_stores]
        for (sku, store), units in zip(sku_stores, forecaster.predict(rows)):
            forecasts[(sku, store, week)] = units
            history[(sku, store, week)] = units
    return forecasts