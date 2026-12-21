from flask import Flask
from flask_cors import CORS

from app.config import Config
from app.extensions import db, migrate
from app.errors import register_error_handlers


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    from app.db_models import register_models
    register_models()

    from app.api.routes import api_bp
    app.register_blueprint(api_bp)
    register_error_handlers(app)

    return app
