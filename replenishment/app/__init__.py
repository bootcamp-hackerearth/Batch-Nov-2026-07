
from flask import Flask
from dotenv import load_dotenv

from app.extensions import db, migrate


def create_app():
    load_dotenv()

    from app.config import Config

    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)

    from app.routes import (
        sales_bp,
        forecasts_bp,
        accuracy_bp,
        sku_bp
    )

    app.register_blueprint(sales_bp)
    app.register_blueprint(forecasts_bp)
    app.register_blueprint(accuracy_bp)
    app.register_blueprint(sku_bp)

    return app
