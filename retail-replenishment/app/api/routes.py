from flask import Blueprint, current_app, jsonify, request
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.db_models.sku import SKU
from app.db_models.store import Store
from app.db_models.forecast import Forecast
from app.db_models.replenishment_rec import ReplenishmentRec
from app.db_models.inventory_position import InventoryPosition
from app.ingest.importer import import_sales_csv
from app.forecasting.service import run_forecast
from app.replenish.service import create_recommendation
from app.approval.workflow import decide_recommendation

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")


@api_bp.get("/health")
def health():
    return jsonify({"status": "success", "message": "Retail Replenishment API is running"}), 200


@api_bp.post("/skus")
def create_sku():
    data = request.get_json(silent=True) or {}
    required = {"sku_id", "category", "case_pack", "moq", "lead_time_days", "unit_cost"}
    if not required.issubset(data):
        return jsonify({"error": "missing_fields", "required": sorted(required)}), 400
    try:
        sku = SKU(**{key: data[key] for key in required})
        db.session.add(sku)
        db.session.commit()
    except (TypeError, ValueError, IntegrityError) as exc:
        db.session.rollback()
        return jsonify({"error": "invalid_sku", "message": str(exc)}), 400
    return jsonify({"sku_id": sku.sku_id}), 201


@api_bp.post("/stores")
def create_store():
    data = request.get_json(silent=True) or {}
    if not all(data.get(key) for key in ("store_id", "format", "region")):
        return jsonify({"error": "store_id, format and region are required"}), 400
    store = Store(store_id=data["store_id"], format=data["format"], region=data["region"])
    db.session.add(store)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "store already exists"}), 409
    return jsonify({"store_id": store.store_id}), 201


@api_bp.post("/inventory")
def upsert_inventory():
    data = request.get_json(silent=True) or {}
    if not data.get("sku_id") or not data.get("store_id"):
        return jsonify({"error": "sku_id and store_id are required"}), 400
    if db.session.get(SKU, data["sku_id"]) is None or db.session.get(Store, data["store_id"]) is None:
        return jsonify({"error": "unknown SKU or store"}), 404
    row = InventoryPosition.query.filter_by(
        sku_id=data["sku_id"], store_id=data["store_id"]
    ).first()
    if row is None:
        row = InventoryPosition(sku_id=data["sku_id"], store_id=data["store_id"])
        db.session.add(row)
    for field in ("on_hand", "on_order", "reserved"):
        if field in data:
            value = data[field]
            if not isinstance(value, int) or value < 0:
                return jsonify({"error": f"{field} must be a non-negative integer"}), 400
            setattr(row, field, value)
    db.session.commit()
    return jsonify({"message": "inventory saved"}), 200


@api_bp.post("/sales/import")
def sales_import():
    uploaded = request.files.get("file")
    if uploaded is None:
        return jsonify({"error": "CSV file is required in form field 'file'"}), 400
    try:
        count = import_sales_csv(uploaded.stream)
    except ValueError as exc:
        return jsonify({"error": "invalid_csv", "message": str(exc)}), 400
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "unknown SKU or store, or duplicate data"}), 400
    return jsonify({"imported_rows": count}), 201


@api_bp.post("/forecasts/runs")
def forecasts_run():
    try:
        result = run_forecast(
            horizon_weeks=current_app.config["FORECAST_HORIZON_WEEKS"],
            min_history_weeks=current_app.config["MIN_HISTORY_WEEKS"],
        )
    except RuntimeError as exc:
        return jsonify({"error": "forecast_conflict", "message": str(exc)}), 409
    return jsonify(result), 201


@api_bp.get("/forecasts")
def forecasts_list():
    sku_id = request.args.get("sku_id")
    store_id = request.args.get("store_id")
    if not sku_id or not store_id:
        return jsonify({"error": "sku_id and store_id are required"}), 400
    if db.session.get(SKU, sku_id) is None or db.session.get(Store, store_id) is None:
        return jsonify({"error": "unknown SKU or store"}), 404
    rows = Forecast.query.filter_by(sku_id=sku_id, store_id=store_id).order_by(Forecast.week_start).all()
    return jsonify([{
        "run_id": row.run_id,
        "sku_id": row.sku_id,
        "store_id": row.store_id,
        "week_start": row.week_start.isoformat(),
        "model": row.model,
        "units": row.units,
        "provisional": row.provisional,
    } for row in rows]), 200


@api_bp.post("/replenishment/<string:sku_id>/<string:store_id>")
def generate_recommendation(sku_id, store_id):
    try:
        rec = create_recommendation(
            sku_id,
            store_id,
            current_app.config["SERVICE_LEVEL_Z"],
            current_app.config["APPROVAL_THRESHOLD_INR"],
        )
    except LookupError as exc:
        return jsonify({"error": "not_found", "message": str(exc)}), 404
    except ValueError as exc:
        return jsonify({"error": "invalid_request", "message": str(exc)}), 400
    return jsonify(recommendation_json(rec)), 201


@api_bp.get("/recommendations")
def recommendations_list():
    status = request.args.get("status")
    allowed = {"pending", "auto_approved", "approved", "rejected"}
    query = ReplenishmentRec.query
    if status:
        if status not in allowed:
            return jsonify({"error": "unknown status", "allowed": sorted(allowed)}), 400
        query = query.filter_by(status=status)
    return jsonify([recommendation_json(row) for row in query.order_by(ReplenishmentRec.rec_id).all()]), 200


@api_bp.post("/recommendations/<int:rec_id>/decision")
def recommendation_decision(rec_id):
    data = request.get_json(silent=True) or {}
    try:
        rec = decide_recommendation(
            rec_id, data.get("approver"), data.get("decision"), data.get("reason")
        )
    except LookupError as exc:
        return jsonify({"error": "not_found", "message": str(exc)}), 404
    except RuntimeError as exc:
        return jsonify({"error": "conflict", "message": str(exc)}), 409
    except ValueError as exc:
        return jsonify({"error": "invalid_decision", "message": str(exc)}), 400
    return jsonify(recommendation_json(rec)), 200


@api_bp.get("/accuracy")
def accuracy():
    return jsonify({
        "error": "not_implemented",
        "message": "Holdout actuals and forecast evaluation data are not yet stored by this baseline implementation."
    }), 501


def recommendation_json(rec):
    return {
        "rec_id": rec.rec_id,
        "sku_id": rec.sku_id,
        "store_id": rec.store_id,
        "reorder_point": rec.reorder_point,
        "safety_stock": rec.safety_stock,
        "order_qty": rec.order_qty,
        "order_value": float(rec.order_value),
        "status": rec.status,
        "drivers": rec.drivers,
    }
