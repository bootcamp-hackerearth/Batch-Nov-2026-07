from sqlalchemy import insert

from app.extensions import db
from app.db_models import ForecastComparison


def save_comparison(run_id, comparison, evaluation):

    if comparison.empty:
        return 0

    selected_models = evaluation.set_index(
        "category"
    )["selected_model"].to_dict()

    records = []

    for row in comparison.itertuples(index=False):

        records.append({
            "run_id": run_id,
            "sku_id": row.sku_id,
            "store_id": row.store_id,
            "week_start": row.week_start.date(),
            "category": row.category,
            "actual_units": float(row.actual_units),
            "baseline_units": float(row.baseline_units),
            "model_units": float(row.model_units),
            "selected_model": selected_models[
                row.category
            ]
        })

    db.session.execute(
        insert(ForecastComparison),
        records
    )

    return len(records)


def get_comparison(run_id, sku_id, store_id):

    return ForecastComparison.query.filter_by(
        run_id=run_id,
        sku_id=sku_id,
        store_id=store_id
    ).order_by(
        ForecastComparison.week_start
    ).all()