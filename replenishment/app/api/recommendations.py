from flask import Blueprint, request, jsonify, abort

from app.db_models import ReplenishmentRec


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
