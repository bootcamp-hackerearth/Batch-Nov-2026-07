from flask import Flask, jsonify

def create_app():
    app = Flask(__name__)

    @app.route("/", methods=["GET"])
    def home():
        return jsonify({
            "project": "Demand Forecasting & Replenishment",
            "pod": "07",
            "sprint": 2,
            "status": "running"
        }), 200

    return app
