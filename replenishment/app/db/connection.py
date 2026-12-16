"""Database connection helpers. The URL comes from the environment, never from the code."""
import os
from typing import Optional

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:                       # python-dotenv is optional
    pass


def get_database_url(name: str = "DATABASE_URL") -> str:
    url = os.getenv(name)
    if not url:
        raise RuntimeError(f"{name} is not set. Copy .env.example to .env and fill it in.")
    return url


def get_engine(url: Optional[str] = None) -> Engine:
    """An engine that checks a connection is alive before using it (MySQL drops idle ones)."""
    return create_engine(url or get_database_url(), pool_pre_ping=True)
