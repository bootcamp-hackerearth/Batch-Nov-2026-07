
from flask import Blueprint, request, jsonify
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import text

from app.extensions import db
from app.models import (
    Forecast,
    SKU,
    Store,
    SalesWeekly,
    ReplenishmentRec,
    Approval
)
from app.services import (
    process_sales_csv,
    generate_forecasts,
    calculate_wape,
    create_replenishment_recommendations
)

sales_bp = Blueprint("sales", __name__, url_prefix="/api/v1/sales")

forecasts_bp = Blueprint(
    "forecasts",
    __name__,
    url_prefix="/api/v1/forecasts"
)

accuracy_bp = Blueprint(
    "accuracy",
    __name__,
    url_prefix="/api/v1"
)


@sales_bp.route("/import", methods=["POST"])
def import_sales():
    if "file" not in request.files:
        return jsonify({"error": "CSV file is required"}), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({"error": "CSV file is required"}), 400

    if not file.filename.lower().endswith(".csv"):
        return jsonify({"error": "Only CSV files are allowed"}), 400

    try:
        content = file.read().decode("utf-8")
        rows_loaded, rejected_rows = process_sales_csv(content)

        return jsonify({
            "message": "CSV import completed",
            "rows_loaded": rows_loaded,
            "rejected_rows": rejected_rows
        }), 200

    except (UnicodeDecodeError, ValueError) as error:
        db.session.rollback()
        return jsonify({"error": str(error)}), 400

    except Exception:
        db.session.rollback()
        return jsonify({"error": "CSV import failed"}), 500



@forecasts_bp.route("/runs", methods=["POST"])
def create_forecast_run():
    if not request.is_json:
        return jsonify({"error": "JSON body is required"}), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "JSON body must be an object"}), 400

    horizon_weeks = data.get("horizon_weeks", 8)

    if (
        type(horizon_weeks) is not int
        or horizon_weeks < 1
        or horizon_weeks > 8
    ):
        return jsonify({
            "error": "horizon_weeks must be between 1 and 8"
        }), 400

    stock_inputs = data.get("stock_inputs")

    if stock_inputs is not None:
        if not isinstance(stock_inputs, list) or not stock_inputs:
            return jsonify({
                "error": "stock_inputs must be a non-empty list"
            }), 400

    lock_name = "forecast_generation_lock"

    try:
        with db.engine.connect() as lock_connection:

            result = lock_connection.execute(
                text("SELECT GET_LOCK(:lock_name, 0)"),
                {"lock_name": lock_name}
            ).scalar()

            if result != 1:
                return jsonify({
                    "error": "A forecast run is already in progress"
                }), 409

            try:
                run_id, total_forecasts = generate_forecasts(
                    horizon_weeks
                )

                recommendations_created = 0

                if stock_inputs is not None:
                    created = create_replenishment_recommendations(
                        run_id,
                        stock_inputs
                    )
                    recommendations_created = len(created)

                return jsonify({
                    "run_id": run_id,
                    "status": "completed",
                    "forecasts_created": total_forecasts,
                    "recommendations_created": recommendations_created
                }), 200

            except ValueError as error:
                db.session.rollback()
                return jsonify({"error": str(error)}), 400

            except Exception:
                db.session.rollback()
                return jsonify({
                    "error": "Forecast generation failed"
                }), 500

            finally:
                lock_connection.execute(
                    text("SELECT RELEASE_LOCK(:lock_name)"),
                    {"lock_name": lock_name}
                )
                lock_connection.commit()

    except Exception:
        db.session.rollback()
        return jsonify({
            "error": "Forecast generation failed"
        }), 500


@forecasts_bp.route("", methods=["GET"])
def get_forecasts():
    if "sku_id" in request.args and not request.args.get("sku_id"):
        return jsonify({"error": "sku_id cannot be empty"}), 400

    if "store_id" in request.args and not request.args.get("store_id"):
        return jsonify({"error": "store_id cannot be empty"}), 400

    sku_id = request.args.get("sku_id")
    store_id = request.args.get("store_id")

    if sku_id and not db.session.get(SKU, sku_id):
        return jsonify({"error": "SKU not found"}), 404

    if store_id and not db.session.get(Store, store_id):
        return jsonify({"error": "Store not found"}), 404

    query = Forecast.query

    if sku_id:
        query = query.filter_by(sku_id=sku_id)

    if store_id:
        query = query.filter_by(store_id=store_id)

    forecasts = query.order_by(
        Forecast.week_start.asc()
    ).all()

    return jsonify({
        "forecasts": [
            {
                "run_id": item.run_id,
                "sku_id": item.sku_id,
                "store_id": item.store_id,
                "week_start": item.week_start.isoformat(),
                "model": item.model,
                "units": float(item.units),
                "provisional": item.provisional
            }
            for item in forecasts
        ]
    }), 200


@accuracy_bp.route("/accuracy", methods=["GET"])
def get_accuracy():
    category = request.args.get("category")

    forecast_query = Forecast.query.join(
        SKU,
        Forecast.sku_id == SKU.sku_id
    )

    if category:
        forecast_query = forecast_query.filter(
            SKU.category == category
        )

    if not forecast_query.first():
        return jsonify({
            "error": "No forecast run found"
        }), 404

    sales_query = (
        db.session.query(SalesWeekly, SKU)
        .join(SKU, SalesWeekly.sku_id == SKU.sku_id)
    )

    if category:
        sales_query = sales_query.filter(
            SKU.category == category
        )

    sales_records = sales_query.order_by(
        SalesWeekly.week_start.asc()
    ).all()

    if not sales_records:
        return jsonify({
            "category": category,
            "models": {},
            "message": "No holdout actual data available"
        }), 200

    all_weeks = sorted({
        sales.week_start
        for sales, sku in sales_records
    })

    if len(all_weeks) <= 8:
        return jsonify({
            "category": category,
            "models": {},
            "message": "At least 9 weeks of sales history are required"
        }), 200

    holdout_weeks = set(all_weeks[-8:])

    training_records = [
        (sales, sku)
        for sales, sku in sales_records
        if sales.week_start not in holdout_weeks
    ]

    holdout_records = [
        (sales, sku)
        for sales, sku in sales_records
        if sales.week_start in holdout_weeks
    ]

    category_totals = {}
    category_counts = {}

    for sales, sku in training_records:
        category_name = sku.category

        category_totals[category_name] = (
            category_totals.get(category_name, 0)
            + float(sales.units)
        )

        category_counts[category_name] = (
            category_counts.get(category_name, 0) + 1
        )

    category_averages = {
        category_name: (
            category_totals[category_name]
            / category_counts[category_name]
        )
        for category_name in category_totals
    }

    total_error = 0
    total_actual = 0
    records_compared = 0

    for sales, sku in holdout_records:
        predicted_units = category_averages.get(sku.category)

        if predicted_units is None:
            continue

        actual_units = float(sales.units)

        total_error += abs(actual_units - predicted_units)
        total_actual += actual_units
        records_compared += 1

    if records_compared == 0:
        return jsonify({
            "category": category,
            "models": {},
            "message": "No matching holdout actual data"
        }), 200

    wape = (
        round((total_error / total_actual) * 100, 2)
        if total_actual > 0
        else None
    )

    return jsonify({
        "category": category,
        "holdout_weeks": 8,
        "training_weeks": len(all_weeks) - 8,
        "models": {
            "category_average": {
                "wape": wape,
                "records_compared": records_compared
            }
        }
    }), 200


@accuracy_bp.route("/recommendations", methods=["GET"])
def get_recommendations():
    status = request.args.get("status", "pending")

    allowed_statuses = {
        "pending",
        "approved",
        "rejected",
        "auto_approved"
    }

    if status not in allowed_statuses:
        return jsonify({
            "error": "Invalid recommendation status"
        }), 400

    query = (
        ReplenishmentRec.query
        .join(SKU, ReplenishmentRec.sku_id == SKU.sku_id)
    )

    query = query.filter(ReplenishmentRec.status == status)

    recommendations = query.order_by(
        ReplenishmentRec.created_at.desc()
    ).all()

    return jsonify({
        "recommendations": [
            {
                "rec_id": item.rec_id,
                "sku_id": item.sku_id,
                "store_id": item.store_id,
                "created_at": item.created_at.isoformat(),
                "reorder_point": float(item.reorder_point),
                "safety_stock": float(item.safety_stock),
                "order_qty": item.order_qty,
                "order_value": float(item.order_value),
                "status": item.status,
                "drivers": item.drivers
            }
            for item in recommendations
        ]
    }), 200


@accuracy_bp.route(
    "/recommendations/<rec_id>/decision",
    methods=["POST"]
)
def decide_recommendation(rec_id):
    data = request.get_json(silent=True) or {}

    decision = data.get("decision")
    reason = data.get("reason")

    if decision not in ["approve", "reject"]:
        return jsonify({"error": "Invalid decision"}), 400

    if decision == "reject" and (
        not isinstance(reason, str) or not reason.strip()
    ):
        return jsonify({"error": "Reason is required"}), 400

    recommendation = db.session.get(ReplenishmentRec, rec_id)

    if recommendation is None:
        return jsonify({"error": "Recommendation not found"}), 404

    if recommendation.status != "pending":
        return jsonify({
            "error": "Recommendation is not pending"
        }), 409

    recommendation.status = (
        "approved" if decision == "approve" else "rejected"
    )

    approval = Approval(
        approval_id=str(uuid4()),
        rec_id=rec_id,
        approver="api_user",
        decision=decision,
        reason=reason,
        decided_at=datetime.now(timezone.utc)
    )

    db.session.add(approval)
    db.session.commit()

    return jsonify({"status": recommendation.status}), 200
