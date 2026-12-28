
from flask import Flask
from dotenv import load_dotenv

load_dotenv()

from app.config import Config
from app.extensions import db, migrate
from app.api.sales_routes import sales_bp
from app.api.forecast_routes import forecast_bp
from app.api.inventory_routes import inventory_bp
from app.api.master_routes import master_bp
from app.api.dashboard_routes import dashboard_bp
from app.web.routes import web_bp


def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)

    app.register_blueprint(sales_bp)
    app.register_blueprint(forecast_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(master_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(web_bp)

    return app
