from flask import Flask

from app.config import Config
from app.extensions import db, cors, migrate

from app.db_models import (
    SKU,
    Store,
    SalesWeekly,
    Forecast,
    ForecastRun,
    ReplenishmentRec,
    Approval,
    SalesDaily,
    Inventory,
    Promotion,
    Holiday
)

from app.api import register_blueprints
from app.api.frontend import frontend_bp
from app.errors import register_error_handlers


def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    db.init_app(app)

    migrate.init_app(app, db)

    cors.init_app(
        app,
        resources={
            r"/api/v1/.*": {
                "origins": app.config["CORS_ORIGINS"]
            }
        }
    )

    register_blueprints(app)

    app.register_blueprint(frontend_bp)

    register_error_handlers(app)

    return app