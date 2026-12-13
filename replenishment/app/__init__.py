from flask import Flask
from app.config import Config
from app.extensions import db
from app.api.sales_routes import sales_bp

def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    db.init_app(app)
    app.register_blueprint(sales_bp)
    return app