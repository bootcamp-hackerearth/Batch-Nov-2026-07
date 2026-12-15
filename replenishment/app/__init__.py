from flask import Flask
from app.config import Config
from app.extensions import db

from app.db_models import (
    SKU,
    Store,
    SalesWeekly,
    Forecast,
    ReplenishmentRec
)

from app.api import register_blueprints


def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    db.init_app(app)

    register_blueprints(app)

    return app
