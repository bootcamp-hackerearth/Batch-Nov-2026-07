from flask import Blueprint, request, jsonify, abort

from app.db_models import ReplenishmentRec
from app.approval import process_decision


recommendations_bp = Blueprint(
    "recommendations",
    __name__,
    url_prefix="/api/v1/recommendations"
)


@recommendations_bp.route("", methods=["GET"])
def get_recommendations():

    status = request.args.get("status", "pending")

    valid_statuses = [
        "pending",
        "approved",
        "rejected",
        "auto_approved"
    ]

    if status not in valid_statuses:
        abort(400, description="Unknown recommendation status")

    recommendations = ReplenishmentRec.query.filter_by(
        status=status
    ).order_by(
        ReplenishmentRec.created_at.desc()
    ).all()

    result = []

    for recommendation in recommendations:

        result.append({
            "rec_id": recommendation.rec_id,
            "sku_id": recommendation.sku_id,
            "store_id": recommendation.store_id,
            "order_qty": recommendation.order_qty,
            "order_value": float(recommendation.order_value),
            "drivers": recommendation.drivers
        })

    return jsonify(result), 200


@recommendations_bp.route(
    "/<string:rec_id>/decision",
    methods=["POST"]
)
def decide_recommendation(rec_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        abort(400, description="Valid JSON is required")

    decision = data.get("decision")
    reason = data.get("reason", "")

    status = process_decision(
        rec_id=rec_id,
        decision=decision,
        reason=reason
    )

    return jsonify({
        "status": status
    }), 200
