import os

from dotenv import load_dotenv
from sqlalchemy.engine import URL


load_dotenv()


class Config:

    SECRET_KEY = os.getenv("SECRET_KEY")

    DATABASE_URL = os.getenv("DATABASE_URL") or URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv(
            "DB_NAME",
            "replenishment_db"
        )
    )

    SQLALCHEMY_DATABASE_URI = DATABASE_URL

    SQLALCHEMY_TRACK_MODIFICATIONS = False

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

    TIMEZONE = os.getenv(
        "TIMEZONE",
        "Asia/Kolkata"
    )

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://127.0.0.1:5500,http://localhost:5500"
        ).split(",")
        if origin.strip()
    ]