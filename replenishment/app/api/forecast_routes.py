import uuid
from threading import Thread

from flask import Blueprint, request, jsonify, current_app

from app.extensions import db
from app.accuracy.wape import evaluate_baseline_wape
from app.services.replenishment import (
    generate_replenishment,
    RecommendationConflictError
)
from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError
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

    sku_id = request.args.get("sku_id", "").strip()
    store_id = request.args.get("store_id", "").strip()
    model = request.args.get("model", "").strip().lower()
    provisional = request.args.get("provisional", "").strip().lower()

    if model not in ("", "baseline", "lightgbm"):
        return jsonify({"error": "Invalid model"}), 400

    if provisional not in ("", "true", "false"):
        return jsonify({"error": "provisional must be true or false"}), 400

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
    query = Forecast.query.filter_by(
        run_id=latest_run.run_id,
        sku_id=sku_id,
        store_id=store_id
    )

    if model:
        query = query.filter_by(model=model)

    if provisional:
        query = query.filter_by(provisional=(provisional == "true"))

    forecasts = query.order_by(Forecast.week_start).all()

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
# 5. GET - List Recommendations
# --------------------------------------------------

@forecast_bp.route("/api/v1/recommendations", methods=["GET"])
def get_recommendations():
    status = request.args.get("status", "pending").strip().lower()
    sku_id = request.args.get("sku_id", "").strip()
    store_id = request.args.get("store_id", "").strip()
    search = request.args.get("search", "").strip()

    if status not in ("pending", "approved", "rejected", "auto_approved", "all"):
        return jsonify({"error": "Invalid status"}), 400

    query = ReplenishmentRec.query

    if status != "all":
        query = query.filter_by(status=status)

    if sku_id:
        query = query.filter_by(sku_id=sku_id)

    if store_id:
        query = query.filter_by(store_id=store_id)

    if search:
        query = query.join(SKU, SKU.sku_id == ReplenishmentRec.sku_id).join(
            Store, Store.store_id == ReplenishmentRec.store_id
        ).filter(or_(
            ReplenishmentRec.rec_id.contains(search, autoescape=True),
            ReplenishmentRec.sku_id.contains(search, autoescape=True),
            ReplenishmentRec.store_id.contains(search, autoescape=True),
            SKU.product_name.contains(search, autoescape=True),
            Store.store_name.contains(search, autoescape=True)
        ))

    records = query.order_by(
        ReplenishmentRec.created_at.desc(), ReplenishmentRec.rec_id.desc()
    ).all()

    return jsonify([
        {
            "rec_id": rec.rec_id,
            "sku_id": rec.sku_id,
            "store_id": rec.store_id,
            "order_qty": rec.order_qty,
            "order_value": float(rec.order_value),
            "status": rec.status,
            "drivers": rec.drivers
        }
        for rec in records
    ]), 200


# --------------------------------------------------
# 6. POST - Approve or Reject Recommendation
# --------------------------------------------------

@forecast_bp.route(
    "/api/v1/recommendations/<rec_id>/decision",
    methods=["POST"]
)
def recommendation_decision(rec_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({"error": "Request body is required"}), 400

    decision = data.get("decision")
    reason = data.get("reason")

    if decision not in ["approve", "reject"]:
        return jsonify({"error": "Invalid decision"}), 400

    if decision == "reject":
        if not isinstance(reason, str) or not reason.strip():
            return jsonify({
                "error": "Reason is required for rejection"
            }), 400

        reason = reason.strip()

        if len(reason) > 255:
            return jsonify({
                "error": "Reason must not exceed 255 characters"
            }), 400
    else:
        reason = None

    try:
        recommendation = (
            ReplenishmentRec.query
            .filter_by(rec_id=rec_id)
            .populate_existing()
            .with_for_update()
            .first()
        )

        if recommendation is None:
            db.session.rollback()
            return jsonify({
                "error": "Recommendation not found"
            }), 404

        if recommendation.status != "pending":
            db.session.rollback()
            return jsonify({
                "error": "Recommendation already decided"
            }), 409

        status = "approved" if decision == "approve" else "rejected"
        recommendation.status = status

        approval = Approval(
            approval_id=str(uuid.uuid4()),
            rec_id=rec_id,
            approver="manager",
            decision=decision,
            reason=reason
        )

        db.session.add(approval)
        db.session.commit()

        return jsonify({"status": status}), 200

    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Recommendation decision failed")

        return jsonify({
            "error": "Unable to save recommendation decision"
        }), 500
# --------------------------------------------------
# 7. POST - Generate Replenishment Recommendation (F-06)
# --------------------------------------------------

@forecast_bp.route(
    "/api/v1/recommendations/generate",
    methods=["POST"]
)
def generate_recommendation():
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({"error": "Request body is required"}), 400

    for field in ("sku_id", "store_id"):
        if field not in data:
            return jsonify({"error": f"{field} is required"}), 400

        if not isinstance(data[field], str) or not data[field].strip():
            return jsonify({
                "error": f"{field} must be a non-empty string"
            }), 400

    has_on_hand = "on_hand" in data
    has_on_order = "on_order" in data

    if has_on_hand != has_on_order:
        return jsonify({
            "error": "on_hand and on_order must be supplied together"
        }), 400

    arguments = {
        "sku_id": data["sku_id"].strip(),
        "store_id": data["store_id"].strip()
    }

    if has_on_hand:
        arguments["on_hand"] = data["on_hand"]
        arguments["on_order"] = data["on_order"]

    try:
        result = generate_replenishment(**arguments)

    except RecommendationConflictError as error:
        return jsonify({
            "error": str(error),
            "rec_id": error.rec_id,
            "status": error.status
        }), 409

    except LookupError as error:
        return jsonify({"error": str(error)}), 404

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Recommendation generation failed")
        return jsonify({"error": "Unable to save recommendation"}), 500

    if result is None:
        return jsonify({
            "message": "Replenishment is not required"
        }), 200

    return jsonify(result), 201
# --------------------------------------------------
# 8. GET - Approval History
# --------------------------------------------------

@forecast_bp.route("/api/v1/approvals", methods=["GET"])
def get_approvals():
    decision = request.args.get("decision", "all").strip()
    store_id = request.args.get("store_id", "").strip()

    if decision not in ["all", "approve", "reject"]:
        return jsonify({"error": "Invalid decision filter"}), 400

    try:
        if store_id and db.session.get(Store, store_id) is None:
            return jsonify({"error": "Store not found"}), 404

        query = (
            db.session.query(Approval, ReplenishmentRec, SKU, Store)
            .join(
                ReplenishmentRec,
                Approval.rec_id == ReplenishmentRec.rec_id
            )
            .join(SKU, ReplenishmentRec.sku_id == SKU.sku_id)
            .join(Store, ReplenishmentRec.store_id == Store.store_id)
        )

        if decision != "all":
            query = query.filter(Approval.decision == decision)

        if store_id:
            query = query.filter(
                ReplenishmentRec.store_id == store_id
            )

        records = query.order_by(
            Approval.decided_at.desc(),
            Approval.approval_id.desc()
        ).all()

        return jsonify([
            {
                "approval_id": approval.approval_id,
                "rec_id": recommendation.rec_id,
                "sku_id": sku.sku_id,
                "product_name": sku.product_name,
                "store_id": store.store_id,
                "store_name": store.store_name,
                "order_qty": recommendation.order_qty,
                "order_value": float(recommendation.order_value),
                "approver": approval.approver,
                "decision": approval.decision,
                "reason": approval.reason,
                "decided_at": approval.decided_at.isoformat()
            }
            for approval, recommendation, sku, store in records
        ]), 200

    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Approval history retrieval failed")

        return jsonify({
            "error": "Unable to retrieve approval history"
        }), 500