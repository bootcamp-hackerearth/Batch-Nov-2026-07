from flask import Blueprint, jsonify, request

from app.ingest.importer import import_sales_csv


sales_bp = Blueprint(
    "sales",
    __name__,
    url_prefix="/api/v1/sales"
)


@sales_bp.route("/import", methods=["POST"])
def import_sales():
    if "file" not in request.files:
        return jsonify({
            "error": "Bad Request",
            "message": "CSV file is required",
            "status": 400
        }), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({
            "error": "Bad Request",
            "message": "No file selected",
            "status": 400
        }), 400

    if not file.filename.lower().endswith(".csv"):
        return jsonify({
            "error": "Bad Request",
            "message": "Only CSV files are allowed",
            "status": 400
        }), 400

    try:
        result = import_sales_csv(file)

        return jsonify(result), 200

    except ValueError as error:
        return jsonify({
            "error": "Bad Request",
            "message": str(error),
            "status": 400
        }), 400