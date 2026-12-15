from flask import Blueprint, request, jsonify

from app.extensions import db
from app.services import process_sales_csv


sales_bp = Blueprint("sales", __name__, url_prefix="/api/v1/sales")


@sales_bp.route("/import", methods=["POST"])
def import_sales():
    if "file" not in request.files:
        return jsonify({"error": "CSV file is required"}), 400

    file = request.files["file"]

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