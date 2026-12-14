
import uuid

from flask import Blueprint, request, jsonify

from app.extensions import db
from app.accuracy.wape import evaluate_baseline_wape
from app.services.inventory import calculate_replenishment
from app.explanations.drivers import generate_recommendation_drivers
from app.models import (
    ForecastRun,
    Forecast,
    SKU,
    Store,
    SalesWeekly,
    ReplenishmentRec,
    Approval
)

forecast_bp = Blueprint("forecasts", __name__)


# --------------------------------------------------
# 1. POST - Start Forecast Run
# --------------------------------------------------

@forecast_bp.route("/api/v1/forecasts/runs", methods=["POST"])
def start_forecast_run():

    data = request.get_json()

    if not data:
        return jsonify({"error": "Request body is required"}), 400

    horizon_weeks = data.get("horizon_weeks", 8)

    if (
        not isinstance(horizon_weeks, int)
        or isinstance(horizon_weeks, bool)
        or horizon_weeks <= 0
    ):
        return jsonify({
            "error": "horizon_weeks must be a positive integer"
        }), 400

    # Check whether another forecast run is in progress
    active_run = ForecastRun.query.filter(
        ForecastRun.status.in_(["queued", "running"])
    ).first()

    if active_run:
        return jsonify({
            "error": "A forecast run is already in progress"
        }), 409

    # Generate a unique run ID
    run_id = str(uuid.uuid4())

    new_run = ForecastRun(
        run_id=run_id,
        status="queued",
        horizon_weeks=horizon_weeks
    )

    db.session.add(new_run)
    db.session.commit()

    return jsonify({
        "run_id": run_id,
        "status": "queued"
    }), 202


# --------------------------------------------------
# 2. GET - Retrieve Forecasts
# --------------------------------------------------

@forecast_bp.route("/api/v1/forecasts", methods=["GET"])
def get_forecasts():

    sku_id = request.args.get("sku_id")
    store_id = request.args.get("store_id")

    if not sku_id or not store_id:
        return jsonify({
            "error": "sku_id and store_id are required"
        }), 400

    # Check whether the SKU exists
    sku = SKU.query.filter_by(sku_id=sku_id).first()

    if not sku:
        return jsonify({"error": "SKU not found"}), 404

    # Check whether the store exists
    store = Store.query.filter_by(store_id=store_id).first()

    if not store:
        return jsonify({"error": "Store not found"}), 404

    # Retrieve forecast records
    forecasts = Forecast.query.filter_by(
        sku_id=sku_id,
        store_id=store_id
    ).order_by(Forecast.week_start).all()

    result = []

    for forecast in forecasts:
        result.append({
            "week_start": forecast.week_start.isoformat(),
            "model": forecast.model,
            "units": float(forecast.units),
            "provisional": bool(forecast.provisional)
        })

    return jsonify(result), 200


# --------------------------------------------------
# 3. GET - Calculate Forecast Accuracy (F-05)
# --------------------------------------------------

@forecast_bp.route("/api/v1/accuracy", methods=["GET"])
def get_accuracy():

    category = request.args.get("category")

    if not category:
        return jsonify({"error": "Category is required"}), 400

    try:
        result = evaluate_baseline_wape(category)

        return jsonify({
            "category": result["category"],
            "holdout_weeks": result["holdout_weeks"],
            "records_evaluated": result["records_evaluated"],
            "baseline_wape": result["baseline_wape"],
            "model_wape": None,
            "accepted": None
        }), 200

    except ValueError as error:
        return jsonify({"error": str(error)}), 400


# --------------------------------------------------
# 4. GET - Retrieve Recommendations by Status
# --------------------------------------------------

@forecast_bp.route("/api/v1/recommendations", methods=["GET"])
def get_recommendations():

    # Default status is pending
    status = request.args.get("status", "pending")

    # Validate recommendation status
    allowed_statuses = [
        "pending",
        "approved",
        "rejected",
        "auto_approved"
    ]

    if status not in allowed_statuses:
        return jsonify({
            "error": "Invalid recommendation status"
        }), 400

    # Retrieve recommendations by status
    recommendations = ReplenishmentRec.query.filter_by(
        status=status
    ).all()

    result = []

    for recommendation in recommendations:
        result.append({
            "rec_id": recommendation.rec_id,
            "sku_id": recommendation.sku_id,
            "store_id": recommendation.store_id,
            "order_qty": recommendation.order_qty,
            "order_value": float(recommendation.order_value),
            "drivers": recommendation.drivers or []
        })

    return jsonify(result), 200


# --------------------------------------------------
# 5. POST - Approve or Reject Recommendation
# --------------------------------------------------

@forecast_bp.route(
    "/api/v1/recommendations/<rec_id>/decision",
    methods=["POST"]
)
def recommendation_decision(rec_id):

    data = request.get_json()

    if not data:
        return jsonify({"error": "Request body is required"}), 400

    decision = data.get("decision")
    reason = data.get("reason")

    # Validate decision
    if decision not in ["approve", "reject"]:
        return jsonify({"error": "Invalid decision"}), 400

    # Find recommendation
    recommendation = db.session.get(ReplenishmentRec, rec_id)

    if recommendation is None:
        return jsonify({"error": "Recommendation not found"}), 404

    # Only pending recommendations can be decided
    if recommendation.status != "pending":
        return jsonify({
            "error": "Recommendation already decided"
        }), 409

    # Rejection requires a reason
    if decision == "reject" and (
        not isinstance(reason, str) or not reason.strip()
    ):
        return jsonify({
            "error": "Reason is required for rejection"
        }), 400

    # Update recommendation status
    if decision == "approve":
        recommendation.status = "approved"
    else:
        recommendation.status = "rejected"

    # Save approval history
    approval = Approval(
        approval_id=str(uuid.uuid4()),
        rec_id=rec_id,
        approver="manager",
        decision=decision,
        reason=reason
    )

    db.session.add(approval)
    db.session.commit()

    return jsonify({
        "status": recommendation.status
    }), 200

# --------------------------------------------------
# 6. POST - Generate Replenishment Recommendation (F-06)
# --------------------------------------------------



@forecast_bp.route("/api/v1/recommendations/generate", methods=["POST"])
def generate_recommendation():

    data = request.get_json()

    if not data:
        return jsonify({"error": "Request body is required"}), 400

    required_fields = [
        "sku_id",
        "store_id",
        "forecast_units_next_8w",
        "sigma_daily",
        "on_hand",
        "on_order"
    ]

    # Check required fields
    for field in required_fields:
        if field not in data:
            return jsonify({
                "error": f"{field} is required"
            }), 400

    # Validate numeric inputs
    numeric_fields = [
        "forecast_units_next_8w",
        "sigma_daily",
        "on_hand",
        "on_order"
    ]

    for field in numeric_fields:
        try:
            value = float(data[field])
        except (ValueError, TypeError):
            return jsonify({
                "error": f"{field} must be a valid number"
            }), 400

        if value < 0:
            return jsonify({
                "error": f"{field} cannot be negative"
            }), 400

        # Stock quantities must be whole numbers
        if field in ["on_hand", "on_order"]:
            if not value.is_integer():
                return jsonify({
                    "error": f"{field} must be a whole number"
                }), 400

    # Find SKU
    sku = SKU.query.filter_by(
        sku_id=data["sku_id"]
    ).first()

    if not sku:
        return jsonify({"error": "SKU not found"}), 404

    # Find Store
    store = Store.query.filter_by(
        store_id=data["store_id"]
    ).first()

    if not store:
        return jsonify({"error": "Store not found"}), 404

    # Calculate replenishment
    result = calculate_replenishment(
        forecast_units_next_8w=float(data["forecast_units_next_8w"]),
        sigma_daily=float(data["sigma_daily"]),
        lead_time_days=sku.lead_time_days,
        on_hand=int(data["on_hand"]),
        on_order=int(data["on_order"]),
        case_pack=sku.case_pack,
        moq=sku.moq
    )

    if result is None:
        return jsonify({
            "message": "Replenishment is not required"
        }), 200

    # Calculate order value
    order_value = result["order_qty"] * float(sku.unit_cost)
    
    # Generate recommendation explanations (F-08)
    drivers = generate_recommendation_drivers(
        forecast_units_next_8w=float(data["forecast_units_next_8w"]),
        daily_demand=result["daily_demand"],
        safety_stock=result["safety_stock"],
        reorder_point=result["reorder_point"],
        on_hand=int(data["on_hand"]),
        on_order=int(data["on_order"])
)

    # Determine recommendation status
    status = (
        "auto_approved"
        if order_value <= 50000
        else "pending"
    )

    # Save recommendation
    recommendation = ReplenishmentRec(
        rec_id=str(uuid.uuid4()),
        sku_id=sku.sku_id,
        store_id=store.store_id,
        reorder_point=result["reorder_point"],
        safety_stock=result["safety_stock"],
        order_qty=result["order_qty"],
        order_value=order_value,
        status=status,
        drivers=drivers
    )

    db.session.add(recommendation)
    db.session.commit()

    return jsonify({
        "rec_id": recommendation.rec_id,
        "sku_id": sku.sku_id,
        "store_id": store.store_id,
        "daily_demand": result["daily_demand"],
        "safety_stock": result["safety_stock"],
        "reorder_point": result["reorder_point"],
        "order_qty": result["order_qty"],
        "order_value": order_value,
        "status": status
    }), 201
