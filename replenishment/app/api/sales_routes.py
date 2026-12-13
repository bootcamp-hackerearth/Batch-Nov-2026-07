from flask import Blueprint, request, jsonify
from app.ingest.importer import import_sales_csv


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