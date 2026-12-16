"""Create database tables using Flask-SQLAlchemy metadata."""
from typing import Optional

from sqlalchemy.engine import Engine

from app import create_app
from app.db import Sku
from app.extensions import database

def create_tables(engine: Optional[Engine] = None) -> list[str]:
    """Create the SKU table on a supplied engine, or all tables in the app DB.

    Passing an engine keeps the focused SKU setup used by the SKU model tests.
    With no engine, create every registered model table in the Flask application.
    """
    if engine is not None:
        Sku.__table__.create(bind=engine, checkfirst=True)
        return [Sku.__tablename__]

    app = create_app()
    with app.app_context():
        database.create_all()
        return sorted(database.metadata.tables.keys())


if __name__ == "__main__":
    print("Tables created:", ", ".join(create_tables()))
