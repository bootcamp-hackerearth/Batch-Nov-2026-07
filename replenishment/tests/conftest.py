"""Shared fixtures. MySQL tests need TEST_DATABASE_URL (see .env.example) and are skipped without it."""
import os
import tempfile

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.extensions import database
from app.db import models

os.environ.setdefault("SECRET_KEY", "test-only-key")
os.environ["AUTH_ENABLED"] = "false"
os.environ.setdefault("MODEL_DIR", tempfile.mkdtemp())

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


@pytest.fixture
def sqlite_session():
    """A throw-away in-memory database for testing."""

    engine = create_engine("sqlite://")

    database.Model.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    engine.dispose()


@pytest.fixture(scope="session")
def mysql_engine():
    url = os.getenv("TEST_DATABASE_URL")
    if not url or not url.startswith("mysql"):
        pytest.skip("TEST_DATABASE_URL is not set to a MySQL database")
    engine = create_engine(url, pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            version = conn.execute(text("SELECT VERSION()")).scalar()
    except OperationalError as exc:
        pytest.skip(f"cannot connect to MySQL: {exc.orig}")
    major_minor_patch = tuple(int(p) for p in version.split("-")[0].split(".")[:3])
    if major_minor_patch < (8, 0, 16):
        pytest.fail(f"MySQL {version} does not enforce CHECK constraints; use 8.0.16 or newer")
    yield engine
    engine.dispose()


@pytest.fixture
def mysql_clean(mysql_engine):
    """Start and finish each MySQL test without a sku table."""
    with mysql_engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS sku"))
    yield mysql_engine
    with mysql_engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS sku"))
