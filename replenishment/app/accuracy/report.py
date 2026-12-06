"""Accuracy report (F-05, R-07): baseline vs LightGBM on the last 8 weeks."""
import logging
from collections import defaultdict
from datetime import date, timedelta
from typing import Dict, Iterable, Mapping, Optional, Tuple

from app import config
from app.accuracy.wape import wape
from app.features.features import FeatureBuilder
from app.models.lifecycle import discontinued_series
from app.models.baseline import SeasonalNaiveBaseline
from app.models.lgbm import LightGBMForecaster, forecast_horizon, training_data

logger = logging.getLogger(__name__)
HOLDOUT_WEEKS = 8


def decide(baseline_wape: Optional[float], model_wape: Optional[float]) -> bool:
    """R-07: accept the model only if its WAPE is lower than the baseline WAPE.

    An undefined WAPE (None) means the model is rejected.
    """
    if baseline_wape is None or model_wape is None:
        return False
    return model_wape < baseline_wape


def build_report(weekly_units: Mapping[Tuple[str, str, date], float],
                 sku_category: Mapping[str, str],
                 promotions: Iterable = (), holidays: Iterable = (),
                 model_dir=None, holdout_weeks: int = HOLDOUT_WEEKS) -> Dict[str, dict]:
    """Per category: {baseline_wape, model_wape, accepted, series}.

    The last holdout_weeks weeks are hidden from both models. SKU-stores with fewer
    than MIN_HISTORY_WEEKS weeks of history are left out (F-09 handles them).
    """
    promotions, holidays = tuple(promotions), frozenset(holidays)
    last_week = max(w for (_s, _st, w) in weekly_units)
    origin = last_week - timedelta(weeks=holdout_weeks - 1)       # first holdout week
    known = {k: v for k, v in weekly_units.items() if k[2] < origin}

    stopped = discontinued_series(weekly_units, holdout_weeks)    # R-08: stopped SKU-stores
    history_weeks: Dict[Tuple[str, str], int] = defaultdict(int)
    for (sku, store, _w) in known:
        history_weeks[(sku, store)] += 1
    by_category = defaultdict(list)
    for (sku, store), n in sorted(history_weeks.items()):
        if n >= config.MIN_HISTORY_WEEKS and sku in sku_category and (sku, store) not in stopped:
            by_category[sku_category[sku]].append((sku, store))

    builder = FeatureBuilder(known, promotions, holidays)
    report = {}
    for category, sku_stores in sorted(by_category.items()):
        rows, targets = training_data(builder, known, sku_stores, origin - timedelta(weeks=1))
        model = LightGBMForecaster(category).train(rows, targets, trained_on=date.today())
        if model_dir is not None:
            model.save(model_dir)
        model_fc = forecast_horizon(model, known, sku_stores, origin, holdout_weeks,
                                    promotions, holidays)

        actuals, base_list, model_list = [], [], []
        for sku, store in sku_stores:
            series = {w: v for (s, st, w), v in known.items() if s == sku and st == store}
            base_fc = SeasonalNaiveBaseline(series).forecast_horizon(origin, holdout_weeks)
            for week in sorted(base_fc):
                actuals.append(weekly_units.get((sku, store, week), 0))
                base_list.append(base_fc[week])
                model_list.append(model_fc[(sku, store, week)])

        base_exact = wape(actuals, base_list, digits=None)
        model_exact = wape(actuals, model_list, digits=None)
        accepted = decide(base_exact, model_exact)
        report[category] = {
            "baseline_wape": wape(actuals, base_list),
            "model_wape": wape(actuals, model_list),
            "accepted": accepted,
            "series": len(sku_stores),
        }
        logger.info("%s: baseline WAPE %s, model WAPE %s -> %s", category,
                    report[category]["baseline_wape"], report[category]["model_wape"],
                    "use model" if accepted else "use baseline")
    return report


def main() -> None:
    import argparse
    import logging as _logging
    from pathlib import Path
    from app.ingest.importer import import_sales
    from app.ingest.reference import load_holidays, load_promotions, load_skus

    parser = argparse.ArgumentParser(description="Baseline vs LightGBM accuracy report (F-05).")
    parser.add_argument("--data", default="data/sample", help="folder with the sample CSV files")
    parser.add_argument("--models", default="models_store", help="where to save model files")
    args = parser.parse_args()
    _logging.basicConfig(level=_logging.INFO, format="%(message)s")

    data = Path(args.data)
    result = import_sales(data / "sales_sample.csv")
    weekly_units = {key: totals[0] for key, totals in result.weekly.items()}
    sku_category = {s.sku_id: s.category for s in load_skus(data / "sku_master.csv")}
    report = build_report(weekly_units, sku_category,
                          load_promotions(data / "promotions_sample.csv"),
                          load_holidays(data / "holidays_sample.csv"), model_dir=args.models)
    print(f"{'category':<12}{'series':>7}{'baseline WAPE':>15}{'model WAPE':>12}{'accepted':>10}")
    for category, r in report.items():
        print(f"{category:<12}{r['series']:>7}{r['baseline_wape']:>14}%{r['model_wape']:>11}%"
              f"{str(r['accepted']):>10}")


if __name__ == "__main__":
    main()
