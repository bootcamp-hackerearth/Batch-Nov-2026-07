import pytest
from sqlalchemy import event
from app import create_app
from app.config import Config
from app.extensions import db

@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setattr(
        Config,
        "SQLALCHEMY_DATABASE_URI",
        "sqlite:///:memory:"
    )

    application = create_app()
    application.config["TESTING"] = True
    application.config["FORECAST_MODEL_DIR"] = tmp_path / "forecast_models"

    with application.app_context():

        @event.listens_for(db.engine, "connect")
        def enable_foreign_keys(connection, record):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys = ON")
            cursor.close()

        db.create_all()

        yield application

        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()