import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "local-development-only")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///retail_replenishment.db",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    FORECAST_HORIZON_WEEKS = int(os.getenv("FORECAST_HORIZON_WEEKS", "8"))
    SERVICE_LEVEL_Z = float(os.getenv("SERVICE_LEVEL_Z", "1.65"))
    APPROVAL_THRESHOLD_INR = float(os.getenv("APPROVAL_THRESHOLD_INR", "50000"))
    MIN_HISTORY_WEEKS = int(os.getenv("MIN_HISTORY_WEEKS", "8"))
    TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")
    CORS_ORIGINS = [
        value.strip()
        for value in os.getenv("CORS_ORIGINS", "http://localhost:5001").split(",")
        if value.strip()
    ]


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_ENGINE_OPTIONS = {}
