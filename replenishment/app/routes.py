from flask import Blueprint, request, jsonify
import hashlib
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from statistics import median
from uuid import uuid4
from decimal import Decimal, InvalidOperation
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
import threading

from app.extensions import db
from app.models import (
    Forecast,
    SKU,
    Store,
    SalesWeekly,
    SalesImport,
    ReplenishmentRec,
    Approval
)
from app.services import (
    process_sales_csv,
    calculate_wape,
    generate_forecasts,
    create_replenishment_recommendations
)

# Blueprint declarations
# (existing Blueprint lines inga irukkanum)

forecast_run_lock = threading.Lock()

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
        file_bytes = file.read()
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        existing_import = db.session.get(SalesImport, file_hash)
        if existing_import:
            return jsonify({
                "error": "This CSV file has already been imported",
                "file_name": existing_import.file_name,
                "imported_at": existing_import.imported_at.isoformat()
            }), 409

        content = file_bytes.decode("utf-8")

        rows_loaded, rejected_rows = process_sales_csv(
            content,
            file_hash=file_hash,
            file_name=file.filename
        )

        return jsonify({
            "message": "CSV import completed",
            "rows_loaded": rows_loaded,
            "rejected_rows": rejected_rows,
            "database_data_quality": _build_data_quality_report()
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
def run_forecast():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be a JSON object"
        }), 400

    horizon_weeks = data.get("horizon_weeks", 8)

    if type(horizon_weeks) is not int:
        return jsonify({
            "error": "horizon_weeks must be an integer"
        }), 400

    if not 1 <= horizon_weeks <= 8:
        return jsonify({
            "error": "horizon_weeks must be between 1 and 8"
        }), 400

    if not forecast_run_lock.acquire(blocking=False):
        return jsonify({
            "error": "Another forecast run is already active"
        }), 409

    try:
        result = generate_forecasts(
            horizon_weeks=horizon_weeks
        )

        run_id = None
        forecasts_created = 0

        if isinstance(result, tuple):
            if len(result) >= 1:
                run_id = str(result[0])
            if len(result) >= 2:
                forecasts_created = result[1]

        elif isinstance(result, dict):
            run_id = result.get("run_id")
            forecasts_created = result.get(
                "forecasts_created", 0
            )

        elif isinstance(result, str):
            run_id = result

        if run_id is not None:
            run_id = str(run_id)

        if run_id is not None and forecasts_created == 0:
            forecasts_created = Forecast.query.filter_by(
                run_id=run_id
            ).count()

        recommendations_created = 0

        if run_id is not None:
            try:
                recommendation_result = (
                    create_replenishment_recommendations(run_id)
                )

                if isinstance(recommendation_result, int):
                    recommendations_created = recommendation_result

                elif isinstance(recommendation_result, (list, tuple)):
                    recommendations_created = len(recommendation_result)

                elif isinstance(recommendation_result, dict):
                    recommendations_created = recommendation_result.get(
                        "recommendations_created", 0
                    )

            except Exception:
                db.session.rollback()
                recommendations_created = 0

        return jsonify({
            "run_id": run_id,
            "status": "completed",
            "forecasts_created": forecasts_created,
            "recommendations_created": recommendations_created
        }), 200

    except Exception as error:
        db.session.rollback()

        return jsonify({
            "error": "Forecast generation failed",
            "message": str(error)
        }), 500

    finally:
        forecast_run_lock.release()

# =====================================================
# GET LATEST FORECASTS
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

    query = Forecast.query

    if sku_id:
        query = query.filter_by(sku_id=sku_id)

    if store_id:
        query = query.filter_by(store_id=store_id)

    latest = query.order_by(
        Forecast.created_at.desc(),
        Forecast.week_start.desc()
    ).first()

    if latest is None:
        return jsonify({"forecasts": []}), 200

    if latest.created_at is not None:
        forecasts = query.filter(
            Forecast.created_at == latest.created_at
        ).order_by(
            Forecast.week_start.asc()
        ).all()
    else:
        forecasts = query.filter_by(
            run_id=latest.run_id
        ).order_by(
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
# DASHBOARD COUNTS
# =====================================================

@accuracy_bp.route("/dashboard", methods=["GET"])
def get_dashboard_counts():
    try:
        return jsonify({
            "total_skus": SKU.query.count(),
            "total_stores": Store.query.count(),
            "total_sales_records": SalesWeekly.query.count(),
            "total_forecasts": Forecast.query.count()
        }), 200

    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({
            "error": "Unable to retrieve dashboard counts"
        }), 500
# =====================================================
# CATEGORY LOOKUP
# =====================================================

@accuracy_bp.route("/categories", methods=["GET"])
def get_categories():
    """Return distinct, non-empty SKU categories for the accuracy filter."""
    try:
        rows = (
            db.session.query(SKU.category)
            .filter(SKU.category.isnot(None))
            .distinct()
            .order_by(SKU.category.asc())
            .all()
        )

        categories = [
            category.strip()
            for (category,) in rows
            if isinstance(category, str) and category.strip()
        ]

        # Remove duplicates after trimming whitespace while preserving order.
        categories = list(dict.fromkeys(categories))

        return jsonify({"categories": categories}), 200

    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Unable to retrieve categories"}), 500


# =====================================================
# ACCURACY / WAPE
# =====================================================

@accuracy_bp.route("/accuracy", methods=["GET"])
def get_accuracy():
    from app.services import _evaluate_forecast_models

    category = request.args.get("category")

    if category:
        selected_model, evaluation = _evaluate_forecast_models(
            category=category
        )
    else:
        selected_model, evaluation = _evaluate_forecast_models()

    category_records = evaluation.get(
        "category_average_records_compared",
        evaluation.get("category_records_compared", 0)
    )

    return jsonify({
        "category": category,
        "holdout_weeks": evaluation.get("holdout_weeks", 8),
        "training_weeks": evaluation.get("training_weeks", 0),
        "models": {
            "category_average": {
                "records_compared": category_records,
                "wape": evaluation.get("category_average_wape")
            },
            "seasonal_naive": {
                "records_compared": evaluation.get(
                    "seasonal_records_compared", 0
                ),
                "wape": evaluation.get("seasonal_naive_wape")
            },
            "lightgbm": {
                "records_compared": evaluation.get(
                    "lightgbm_records_compared", 0
                ),
                "wape": evaluation.get("lightgbm_wape")
            }
        },
        "selected_model": selected_model
    }), 200


# REPLENISHMENT RECOMMENDATIONS
# =====================================================



def _build_data_quality_report():
    rows = db.session.query(
        SalesWeekly.sku_id,
        SalesWeekly.store_id,
        SKU.category,
        SalesWeekly.week_start,
        SalesWeekly.units
    ).join(
        SKU, SKU.sku_id == SalesWeekly.sku_id
    ).order_by(
        SalesWeekly.sku_id,
        SalesWeekly.store_id,
        SalesWeekly.week_start
    ).all()

    series = defaultdict(list)

    for row in rows:
        series[(row.sku_id, row.store_id, row.category)].append(row)

    missing_weeks = []
    unusual_sales = []

    for (sku_id, store_id, category), records in series.items():
        dates = [record.week_start for record in records]
        values = [float(record.units) for record in records]

        for previous, current in zip(dates, dates[1:]):
            expected = previous + timedelta(weeks=1)

            while expected < current:
                missing_weeks.append({
                    "sku_id": sku_id,
                    "store_id": store_id,
                    "category": category,
                    "missing_week": expected.isoformat()
                })
                expected += timedelta(weeks=1)

        if values:
            middle = median(values)

            if middle > 0:
                for record in records:
                    units = float(record.units)

                    if units > middle * 1.3 or units < middle * 0.7:
                        unusual_sales.append({
                            "sku_id": sku_id,
                            "store_id": store_id,
                            "category": category,
                            "week_start": record.week_start.isoformat(),
                            "units": units,
                            "series_median": middle
                        })

    return {
        "status": (
            "issues_found"
            if missing_weeks or unusual_sales
            else "passed"
        ),
        "total_records_checked": len(rows),
        "total_series_checked": len(series),
        "missing_weeks_count": len(missing_weeks),
        "unusual_sales_count": len(unusual_sales),
        "missing_weeks": missing_weeks,
        "unusual_sales": unusual_sales,
        "database_modified": False
    }


@accuracy_bp.route("/data-quality", methods=["GET"])
def get_data_quality():
    return jsonify(_build_data_quality_report()), 200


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
