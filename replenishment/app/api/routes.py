from io import StringIO

from flask import jsonify, request

from app.api import api
from app.services.sales_import import import_sales


@api.route("/sales/import", methods=["POST"])
def sales_import():
    """Import sales data from an uploaded CSV file."""

    if "file" not in request.files:
        return jsonify({"error": "CSV file is required"}), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({"error": "No file selected"}), 400

    csv_content = file.read().decode("utf-8-sig")
    csv_file = StringIO(csv_content)

    try:
        result = import_sales(csv_file)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(result), 200