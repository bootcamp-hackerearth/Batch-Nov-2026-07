"""Create every table defined by the models (safe to repeat: existing tables are kept).

    python -m app.db.create_tables
"""
from sqlalchemy import inspect

from app.db import Base
from app.db.connection import get_engine


def create_tables(engine=None) -> list:
    engine = engine or get_engine()
    Base.metadata.create_all(engine)
    return sorted(inspect(engine).get_table_names())


if __name__ == "__main__":
    print("tables in the database:", ", ".join(create_tables()))
