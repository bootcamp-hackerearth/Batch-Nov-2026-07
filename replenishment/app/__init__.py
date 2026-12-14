from flask import Flask, jsonify
from app.config import Config
from app.extensions import db
from app.db_models import SKU

def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    db.init_app(app)

    @app.route("/", methods=["GET"])
    def home():
        return jsonify({
            "project": "Demand Forecasting & Replenishment",
            "pod": "07",
            "sprint": 2,
            "status": "running"
        }), 200

    return app