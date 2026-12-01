import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv is installed on Day 10 with the venv
    pass

DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://localhost/replen")
FORECAST_HORIZON_WEEKS: int = int(os.getenv("FORECAST_HORIZON_WEEKS", "8"))
SERVICE_LEVEL_Z: float = float(os.getenv("SERVICE_LEVEL_Z", "1.65"))
APPROVAL_THRESHOLD_INR: int = int(os.getenv("APPROVAL_THRESHOLD_INR", "50000"))
MIN_HISTORY_WEEKS: int = int(os.getenv("MIN_HISTORY_WEEKS", "8"))
TIMEZONE: str = os.getenv("TIMEZONE", "Asia/Kolkata")