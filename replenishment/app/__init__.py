import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

from app.extensions import database, migrate

load_dotenv()


def create_app() -> Flask:
    """Create and configure the Flask application."""
    logging.basicConfig(level=logging.INFO)
    app = Flask(__name__)

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is not set. Copy .env.example to .env and configure it."
        )

    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is not set. Add it to .env.")

    database.init_app(app)
    migrate.init_app(app, database)

    from app.db import models
    from app.api import api
    from app import auth  # noqa: F401  (adds login and access checks)

    app.register_blueprint(api)

    from app.logging_setup import init_request_logging
    init_request_logging(app)

    @app.get("/dashboard")
    def dashboard():
        return (Path(__file__).parent / "web" / "dashboard.html").read_text(encoding="utf-8")

    return app