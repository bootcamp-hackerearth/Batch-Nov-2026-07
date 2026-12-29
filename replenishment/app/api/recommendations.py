from flask import Blueprint, request, jsonify, abort

from app.db_models import ReplenishmentRec
from app.approval import process_decision
from app.api.validation import optional_store_id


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

    store_id = optional_store_id()
    sku_id = request.args.get("sku_id")
    query = ReplenishmentRec.query.filter_by(status=status)
    if store_id:
        query = query.filter_by(store_id=store_id)
    if sku_id:
        query = query.filter_by(sku_id=sku_id)

    result = [
        recommendation.to_dict()
        for recommendation in query.order_by(
            ReplenishmentRec.created_at.desc()
        ).all()
    ]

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
