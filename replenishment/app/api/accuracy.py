from flask import Blueprint, request, jsonify, abort
from app.api.validation import optional_store_id
from app.accuracy.comparison import get_store_accuracy

from app.accuracy.storage import (
    get_latest_completed_run,
    get_saved_evaluation
)


accuracy_bp = Blueprint(
    "accuracy",
    __name__,
    url_prefix="/api/v1/accuracy"
)


@accuracy_bp.get("")
def get_accuracy():
    store_id = optional_store_id()
    category = request.args.get("category", "").strip()

    if not category:
        abort(400, description="Category is required")

    run = get_latest_completed_run()

    if run is None:
        abort(
            404,
            description="No completed forecast run exists"
        )

    evaluations = get_saved_evaluation(
        run.run_id,
        category
    )

    if not evaluations:
        abort(
            404,
            description="No stored evaluation for category"
        )

    evaluation = evaluations[0]
    if store_id:
        rows = get_store_accuracy(run.run_id, store_id, evaluations)
        if not rows:
            abort(404, description="No store evaluation available")
        return jsonify({
            **rows[0],
            "accepted": evaluation.selected_model == "lightgbm",
            "evaluation_type": "store_diagnostic",
            "selection_scope": "category"
        }), 200

    return jsonify({
        "baseline_wape": (
            round(evaluation.baseline_wape, 1)
            if evaluation.baseline_wape is not None
            else None
        ),
        "model_wape": (
            round(evaluation.model_wape, 1)
            if evaluation.model_wape is not None
            else None
        ),
        "accepted": (
            evaluation.selected_model == "lightgbm"
        )
    }), 200


@accuracy_bp.get("/holdout")
def get_holdout_accuracy():
    store_id = optional_store_id()
    category = request.args.get("category")

    run = get_latest_completed_run()

    if run is None:
        abort(
            422,
            description="No completed forecast run exists"
        )

    evaluations = get_saved_evaluation(
        run.run_id,
        category
    )

    if not evaluations:
        abort(
            404 if category else 422,
            description="No stored evaluation available"
        )

    if store_id:
        return jsonify({
            "run_id": run.run_id,
            "store_id": store_id,
            "holdout_weeks": 8,
            "evaluation_type": "store_diagnostic",
            "selection_scope": "category",
            "categories": get_store_accuracy(run.run_id, store_id, evaluations)
        })

    return jsonify({
        "run_id": run.run_id,
        "holdout_weeks": 8,
        "evaluation_type": "historical_holdout",
        "categories": [
            row.to_dict()
            for row in evaluations
        ]
    })