import pandas as pd

from sqlalchemy import insert

from app.extensions import db
from app.db_models import ForecastEvaluation, ForecastRun


def optional_float(value):
    if pd.isna(value):
        return None

    return float(value)


def save_evaluation(run_id, evaluation, history):
    if evaluation.empty:
        return 0

    latest_week = pd.to_datetime(
        history["week_start"]
    ).max()

    holdout_start = (
        latest_week - pd.Timedelta(weeks=7)
    ).date()

    holdout_end = latest_week.date()

    records = []

    for row in evaluation.itertuples(index=False):
        records.append({
            "run_id": run_id,
            "category": row.category,
            "records": int(row.records),
            "baseline_wape": optional_float(
                row.baseline_wape
            ),
            "model_wape": optional_float(
                row.model_wape
            ),
            "improvement_pct": optional_float(
                row.improvement_pct
            ),
            "selected_model": row.selected_model,
            "holdout_start": holdout_start,
            "holdout_end": holdout_end
        })

    db.session.execute(
        insert(ForecastEvaluation),
        records
    )

    return len(records)


def get_latest_completed_run():
    return ForecastRun.query.filter_by(
        status="completed"
    ).order_by(
        ForecastRun.created_at.desc(),
        ForecastRun.run_id.desc()
    ).first()


def get_saved_evaluation(run_id, category=None):
    query = ForecastEvaluation.query.filter_by(
        run_id=run_id
    )

    if category:
        query = query.filter_by(
            category=category
        )

    return query.order_by(
        ForecastEvaluation.category
    ).all()