
import uuid
from threading import Thread

from flask import Blueprint, request, jsonify, current_app

from app.extensions import db
from app.accuracy.wape import evaluate_baseline_wape
from app.services.inventory import calculate_replenishment
from app.explanations.drivers import generate_recommendation_drivers
from app.forecasting.pipeline import execute_forecast_run
from app.forecasting.ml_model import load_model_metadata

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
# Background Forecast Execution
# --------------------------------------------------

def run_forecast_in_background(app, run_id):

    with app.app_context():

        try:
            execute_forecast_run(run_id)

        except Exception:
            app.logger.exception(
                "Forecast run %s failed",
                run_id
            )


# --------------------------------------------------
# 1. POST - Start Forecast Run
# --------------------------------------------------

@forecast_bp.route("/api/v1/forecasts/runs", methods=["POST"])
def start_forecast_run():

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "error": "Request body is required"
        }), 400

    required_horizon = current_app.config[
        "FORECAST_HORIZON_WEEKS"
    ]

    horizon_weeks = data.get(
        "horizon_weeks",
        required_horizon
    )

    # Validate forecast horizon
    if (
        not isinstance(horizon_weeks, int)
        or isinstance(horizon_weeks, bool)
        or horizon_weeks != required_horizon
    ):
        return jsonify({
            "error": (
                f"horizon_weeks must be {required_horizon}"
            )
        }), 400

    # Check whether another forecast run is in progress
    active_run = ForecastRun.query.filter(
        ForecastRun.status.in_(["queued", "running"])
    ).first()

    if active_run:
        return jsonify({
            "error": "A forecast run is already in progress"
        }), 409

    # Ensure sales history is available
    if SalesWeekly.query.first() is None:
        return jsonify({
            "error": "No sales history available"
        }), 400

    # Generate a unique run ID
    run_id = str(uuid.uuid4())

    new_run = ForecastRun(
        run_id=run_id,
        status="queued",
        horizon_weeks=horizon_weeks
    )

    db.session.add(new_run)
    db.session.commit()

    # Execute forecast in a background thread
    app = current_app._get_current_object()

    worker = Thread(
        target=run_forecast_in_background,
        args=(app, run_id),
        daemon=True
    )

    worker.start()

    return jsonify({
        "run_id": run_id,
        "status": "queued"
    }), 202


# --------------------------------------------------
# 2. GET - Forecast Run Status
# --------------------------------------------------

@forecast_bp.route(
    "/api/v1/forecasts/runs/<run_id>",
    methods=["GET"]
)
def get_forecast_run_status(run_id):

    run = db.session.get(ForecastRun, run_id)

    if run is None:
        return jsonify({
            "error": "Forecast run not found"
        }), 404

    forecast_count = Forecast.query.filter_by(
        run_id=run_id
    ).count()

    return jsonify({
        "run_id": run.run_id,
        "status": run.status,
        "horizon_weeks": run.horizon_weeks,
        "forecast_count": forecast_count
    }), 200


# --------------------------------------------------
# 3. GET - Retrieve Forecasts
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

    # Find the latest completed forecast run
    latest_run = (
        ForecastRun.query
        .join(
            Forecast,
            Forecast.run_id == ForecastRun.run_id
        )
        .filter(
            ForecastRun.status == "completed",
            Forecast.sku_id == sku_id,
            Forecast.store_id == store_id
        )
        .order_by(
            ForecastRun.created_at.desc(),
            ForecastRun.run_id.desc()
        )
        .first()
    )

    if latest_run is None:
        return jsonify([]), 200

    # Retrieve forecasts from the latest completed run
    forecasts = Forecast.query.filter_by(
        run_id=latest_run.run_id,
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
# 4. GET - Forecast Accuracy (F-05)
# --------------------------------------------------

@forecast_bp.route("/api/v1/accuracy", methods=["GET"])
def get_accuracy():

    category = request.args.get("category")

    if not category or not category.strip():

        return jsonify({
            "error": "Category is required"
        }), 400

    category = category.strip()

    if SKU.query.filter_by(category=category).first() is None:

        return jsonify({
            "error": "Category not found"
        }), 404

    # Find the latest completed forecast run
    latest_run = (
        ForecastRun.query
        .join(
            Forecast,
            Forecast.run_id == ForecastRun.run_id
        )
        .join(
            SKU,
            SKU.sku_id == Forecast.sku_id
        )
        .filter(
            ForecastRun.status == "completed",
            SKU.category == category
        )
        .order_by(
            ForecastRun.created_at.desc(),
            ForecastRun.run_id.desc()
        )
        .first()
    )

    if latest_run is None:

        return jsonify({
            "error": "No completed forecast run for this category"
        }), 404

    # Retrieve metadata for the completed run
    metadata = load_model_metadata(
        category,
        latest_run.run_id
    )

    if metadata is not None:

        return jsonify({
            "run_id": latest_run.run_id,
            "category": metadata["category"],
            "holdout_weeks": metadata["holdout_weeks"],
            "records_evaluated": metadata["records_evaluated"],
            "baseline_wape": metadata["baseline_wape"],
            "model_wape": metadata["model_wape"],
            "accepted": metadata["accepted"],
            "selected_model": metadata["selected_model"]
        }), 200

    # Baseline-only evaluation
    try:

        result = evaluate_baseline_wape(category)

        return jsonify({
            "run_id": latest_run.run_id,
            "category": result["category"],
            "holdout_weeks": result["holdout_weeks"],
            "records_evaluated": result["records_evaluated"],
            "baseline_wape": result["baseline_wape"],
            "model_wape": None,
            "accepted": None,
            "selected_model": "baseline"
        }), 200

    except ValueError as error:

        return jsonify({
            "error": str(error)
        }), 400


# --------------------------------------------------
# 6. POST - Approve or Reject Recommendation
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
    recommendation = db.session.get(
        ReplenishmentRec,
        rec_id
    )

    if recommendation is None:
        return jsonify({
            "error": "Recommendation not found"
        }), 404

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
# 7. POST - Generate Replenishment Recommendation (F-06)
# --------------------------------------------------

@forecast_bp.route(
    "/api/v1/recommendations/generate",
    methods=["POST"]
)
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
        forecast_units_next_8w=float(
            data["forecast_units_next_8w"]
        ),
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
    order_value = (
        result["order_qty"] * float(sku.unit_cost)
    )

    # Generate recommendation explanations (F-08)
    drivers = generate_recommendation_drivers(
        forecast_units_next_8w=float(
            data["forecast_units_next_8w"]
        ),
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
