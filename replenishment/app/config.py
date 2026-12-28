
import os
from urllib.parse import quote_plus


class Config:
    # Database configuration
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = quote_plus(os.getenv("DB_PASSWORD", ""))
    DB_NAME = os.getenv("DB_NAME", "replenishment_db")

    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL") or (
        f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Application security
    SECRET_KEY = os.getenv("SECRET_KEY")

    # Business configuration
    FORECAST_HORIZON_WEEKS = int(
        os.getenv("FORECAST_HORIZON_WEEKS", "8")
    )

    SERVICE_LEVEL_Z = float(
        os.getenv("SERVICE_LEVEL_Z", "1.65")
    )

    APPROVAL_THRESHOLD_INR = int(
        os.getenv("APPROVAL_THRESHOLD_INR", "50000")
    )

    MIN_HISTORY_WEEKS = int(
        os.getenv("MIN_HISTORY_WEEKS", "8")
    )

    TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")
