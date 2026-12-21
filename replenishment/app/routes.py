
from flask import Blueprint, request, jsonify
from datetime import datetime, timezone
from uuid import uuid4
from decimal import Decimal, InvalidOperation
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

sku_bp = Blueprint(
    "sku",
    __name__,
    url_prefix="/api/v1/skus"
)


# =====================================================
# SKU HELPER
# =====================================================

def sku_to_dict(sku):
    return {
        "sku_id": sku.sku_id,
        "category": sku.category,
        "case_pack": sku.case_pack,
        "moq": sku.moq,
        "lead_time_days": sku.lead_time_days,
        "unit_cost": (
            float(sku.unit_cost)
            if sku.unit_cost is not None
            else None
        )
    }


def validate_sku_fields(data, existing_sku=None):
    allowed_fields = {
        "sku_id",
        "category",
        "case_pack",
        "moq",
        "lead_time_days",
        "unit_cost"
    }

    unknown_fields = set(data.keys()) - allowed_fields

    if unknown_fields:
        return f"Unknown fields: {', '.join(sorted(unknown_fields))}"

    if "sku_id" in data:
        if not isinstance(data["sku_id"], str) or not data["sku_id"].strip():
            return "sku_id must be a non-empty string"

    if "category" in data:
        if not isinstance(data["category"], str) or not data["category"].strip():
            return "category must be a non-empty string"

    integer_fields = {
        "case_pack": (1, None),
        "moq": (0, None),
        "lead_time_days": (1, 60)
    }

    for field, (minimum, maximum) in integer_fields.items():
        if field in data:
            value = data[field]

            if value is not None:
                if type(value) is not int:
                    return f"{field} must be an integer"

                if value < minimum:
                    return f"{field} must be at least {minimum}"

                if maximum is not None and value > maximum:
                    return f"{field} must not exceed {maximum}"

    if "unit_cost" in data and data["unit_cost"] is not None:
        try:
            value = Decimal(str(data["unit_cost"]))
        except (InvalidOperation, ValueError, TypeError):
            return "unit_cost must be numeric"

        if not value.is_finite() or value < 0:
            return "unit_cost must be a valid non-negative number"

    return None


# =====================================================
# SKU CRUD APIs
# =====================================================

@sku_bp.route("", methods=["POST"])
def create_sku():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be a JSON object"
        }), 400

    if not data.get("sku_id"):
        return jsonify({"error": "sku_id is required"}), 400

    if not data.get("category"):
        return jsonify({"error": "category is required"}), 400

    error = validate_sku_fields(data)

    if error:
        return jsonify({"error": error}), 400

    sku_id = data["sku_id"].strip()

    if db.session.get(SKU, sku_id):
        return jsonify({"error": "SKU already exists"}), 409

    sku = SKU(
        sku_id=sku_id,
        category=data["category"].strip(),
        case_pack=data.get("case_pack"),
        moq=data.get("moq"),
        lead_time_days=data.get("lead_time_days"),
        unit_cost=(
            Decimal(str(data["unit_cost"]))
            if data.get("unit_cost") is not None
            else None
        )
    )

    try:
        db.session.add(sku)
        db.session.commit()

    except Exception:
        db.session.rollback()
        return jsonify({"error": "Unable to create SKU"}), 500

    return jsonify({
        "message": "SKU created successfully",
        "sku": sku_to_dict(sku)
    }), 201


@sku_bp.route("", methods=["GET"])
def get_all_skus():
    skus = SKU.query.order_by(SKU.sku_id).all()

    return jsonify({
        "count": len(skus),
        "skus": [sku_to_dict(sku) for sku in skus]
    }), 200


@sku_bp.route("/<string:sku_id>", methods=["GET"])
def get_sku(sku_id):
    sku = db.session.get(SKU, sku_id)

    if sku is None:
        return jsonify({"error": "SKU not found"}), 404

    return jsonify({
        "sku": sku_to_dict(sku)
    }), 200


@sku_bp.route("/<string:sku_id>", methods=["PUT"])
def update_sku(sku_id):
    sku = db.session.get(SKU, sku_id)

    if sku is None:
        return jsonify({"error": "SKU not found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "error": "A non-empty JSON object is required"
        }), 400

    error = validate_sku_fields(data)

    if error:
        return jsonify({"error": error}), 400

    if "sku_id" in data and data["sku_id"].strip() != sku_id:
        return jsonify({
            "error": "sku_id cannot be changed"
        }), 400

    if "category" in data:
        sku.category = data["category"].strip()

    for field in ["case_pack", "moq", "lead_time_days"]:
        if field in data:
            setattr(sku, field, data[field])

    if "unit_cost" in data:
        sku.unit_cost = (
            Decimal(str(data["unit_cost"]))
            if data["unit_cost"] is not None
            else None
        )

    try:
        db.session.commit()

    except Exception:
        db.session.rollback()
        return jsonify({"error": "Unable to update SKU"}), 500

    return jsonify({
        "message": "SKU updated successfully",
        "sku": sku_to_dict(sku)
    }), 200


@sku_bp.route("/<string:sku_id>", methods=["DELETE"])
def delete_sku(sku_id):
    sku = db.session.get(SKU, sku_id)

    if sku is None:
        return jsonify({"error": "SKU not found"}), 404

    has_sales = SalesWeekly.query.filter_by(
        sku_id=sku_id
    ).first()

    has_forecast = Forecast.query.filter_by(
        sku_id=sku_id
    ).first()

    has_recommendation = ReplenishmentRec.query.filter_by(
        sku_id=sku_id
    ).first()

    if has_sales or has_forecast or has_recommendation:
        return jsonify({
            "error": "SKU cannot be deleted because related records exist"
        }), 409

    try:
        db.session.delete(sku)
        db.session.commit()

    except Exception:
        db.session.rollback()
        return jsonify({"error": "Unable to delete SKU"}), 500

    return jsonify({
        "message": "SKU deleted successfully"
    }), 200


# =====================================================
# SALES CSV IMPORT
# =====================================================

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


# =====================================================
# FORECAST GENERATION
# =====================================================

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


# =====================================================
# GET LATEST FORECASTS ONLY
# =====================================================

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

    # Identify the latest forecast run timestamp
    latest_created_at = db.session.query(
        db.func.max(Forecast.created_at)
    ).scalar()

    if latest_created_at is None:
        return jsonify({
            "forecasts": []
        }), 200

    # Fetch records belonging to the latest run only
    query = Forecast.query.filter(
        Forecast.created_at == latest_created_at
    )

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


# =====================================================
# ACCURACY / WAPE
# =====================================================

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


# =====================================================
# REPLENISHMENT RECOMMENDATIONS
# =====================================================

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


# =====================================================
# APPROVE / REJECT RECOMMENDATION
# =====================================================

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

    try:
        db.session.add(approval)
        db.session.commit()

    except Exception:
        db.session.rollback()
        return jsonify({
            "error": "Unable to process recommendation decision"
        }), 500

    return jsonify({
        "status": recommendation.status
    }), 200
