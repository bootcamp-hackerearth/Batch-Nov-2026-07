import os
from urllib.parse import quote_plus


class Config:
    DB_PASSWORD = quote_plus(os.getenv("DB_PASSWORD", ""))

    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://root:{DB_PASSWORD}"
        "@localhost:3306/replenishment_db"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SECRET_KEY = os.getenv("SECRET_KEY")