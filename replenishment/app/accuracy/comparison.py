from sqlalchemy import insert, func, case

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

def get_store_accuracy(run_id, store_id, evaluations):
    """Diagnostic WAPE, retaining the run's category-wide model selection."""
    model = ForecastComparison
    baseline_error = func.sum(func.abs(model.actual_units - model.baseline_units))
    model_error = func.sum(func.abs(model.actual_units - model.model_units))
    chosen_error = func.sum(func.abs(model.actual_units - case(
        (model.selected_model == "lightgbm", model.model_units),
        else_=model.baseline_units
    )))
    rows = db.session.query(
        model.category, func.count(), func.sum(model.actual_units),
        baseline_error, model_error, chosen_error
    ).filter(
        model.run_id == run_id,
        model.store_id == store_id
    ).group_by(model.category).all()
    totals = {category: (count, actual, base, ml, chosen)
              for category, count, actual, base, ml, chosen in rows}
    result = []
    for evaluation in evaluations:
        if evaluation.category not in totals:
            continue
        count, actual, base, ml, chosen = totals[evaluation.category]
        actual, base, ml, chosen = map(float, (actual, base, ml, chosen))
        wape = lambda error: round(error / actual * 100, 4) if actual else None
        result.append({
            **evaluation.to_dict(),
            "store_id": store_id,
            "records": count,
            "baseline_wape": wape(base),
            "model_wape": wape(ml),
            "selected_wape": wape(chosen),
            "improvement_pct": round(float((base - ml) / base * 100), 4)
                               if actual and base else None,
            "selected_model": evaluation.selected_model
        })
    return result
