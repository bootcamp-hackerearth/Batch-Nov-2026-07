
from datetime import date

from flask import Blueprint, request, jsonify
from sqlalchemy import or_

from app.extensions import db
from app.ingest.importer import import_sales_csv
from app.models import SKU, Store
from app.models.sales_daily import SalesDaily
from app.models.sales_weekly import SalesWeekly


sales_bp = Blueprint("sales", __name__)


@sales_bp.route("/api/v1/sales/import", methods=["POST"])
def import_sales():
    if "file" not in request.files:
        return jsonify({"error": "CSV file is required"}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    result, status_code = import_sales_csv(file)

    return jsonify(result), status_code


def parse_date(value, field_name):
    if not value:
        return None

    try:
        parsed_date = date.fromisoformat(value)

        if parsed_date.isoformat() != value:
            raise ValueError

        return parsed_date
    except ValueError:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format")


def get_sales_history(model, date_column):
    search = request.args.get("search", "").strip()
    store_id = request.args.get("store_id", "").strip()

    if len(search) > 100:
        return jsonify({"error": "Search must not exceed 100 characters"}), 400

    try:
        page = int(request.args.get("page", "1"))
        per_page = int(request.args.get("per_page", "20"))

        if page < 1:
            raise ValueError("Page must be greater than zero")

        if not 1 <= per_page <= 100:
            raise ValueError("Records per page must be between 1 and 100")

        start_date = parse_date(
            request.args.get("start_date", "").strip(),
            "start_date"
        )
        end_date = parse_date(
            request.args.get("end_date", "").strip(),
            "end_date"
        )

        if start_date and end_date and start_date > end_date:
            raise ValueError("Start date cannot be after end date")

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    if store_id and db.session.get(Store, store_id) is None:
        return jsonify({"error": "Store not found"}), 404

    query = (
        db.session.query(model, SKU.product_name, Store.store_name)
        .join(SKU, model.sku_id == SKU.sku_id)
        .join(Store, model.store_id == Store.store_id)
    )

    if search:
        query = query.filter(
            or_(
                model.sku_id.contains(search, autoescape=True),
                SKU.product_name.contains(search, autoescape=True)
            )
        )

    if store_id:
        query = query.filter(model.store_id == store_id)

    if start_date:
        query = query.filter(date_column >= start_date)

    if end_date:
        query = query.filter(date_column <= end_date)

    total_records = query.count()
    total_pages = (total_records + per_page - 1) // per_page

    records = []

    if page <= total_pages:
        rows = (
            query.order_by(
                date_column.desc(),
                model.sku_id.asc(),
                model.store_id.asc()
            )
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )

        for sale, product_name, store_name in rows:
            record = {
                "sku_id": sale.sku_id,
                "product_name": product_name,
                "store_id": sale.store_id,
                "store_name": store_name,
                "units": sale.units,
                "net_sales": (
                    float(sale.net_sales)
                    if sale.net_sales is not None
                    else None
                )
            }

            if model is SalesDaily:
                record["sale_date"] = sale.sale_date.isoformat()
            else:
                record["week_start"] = sale.week_start.isoformat()
                record["promo_flag"] = sale.promo_flag
                record["holiday_flag"] = sale.holiday_flag

            records.append(record)

    return jsonify({
        "records": records,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total_records": total_records,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0
        }
    }), 200


@sales_bp.route("/api/v1/sales/daily", methods=["GET"])
def get_daily_sales():
    return get_sales_history(SalesDaily, SalesDaily.sale_date)


@sales_bp.route("/api/v1/sales/weekly", methods=["GET"])
def get_weekly_sales():
    return get_sales_history(SalesWeekly, SalesWeekly.week_start)
