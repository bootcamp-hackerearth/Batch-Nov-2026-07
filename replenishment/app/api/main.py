from flask import Blueprint, jsonify

main_bp = Blueprint("main", __name__)


@main_bp.route("/", methods=["GET"])
def home():
    return jsonify({
        "project": "Demand Forecasting & Replenishment",
        "pod": "07",
        "sprint": 2,
        "status": "running"
    }), 200
