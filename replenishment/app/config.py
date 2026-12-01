
import os
from pathlib import Path

from dotenv import load_dotenv

# Load settings from the project's .env file
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Database configuration
DATABASE_URL: str = os.getenv(
    "DATABASE_URL", "postgresql://localhost/replen"
)

# Forecasting configuration
FORECAST_HORIZON_WEEKS: int = int(
    os.getenv("FORECAST_HORIZON_WEEKS", "8")
)

MIN_HISTORY_WEEKS: int = int(
    os.getenv("MIN_HISTORY_WEEKS", "8")
)

# Replenishment configuration
SERVICE_LEVEL_Z: float = float(
    os.getenv("SERVICE_LEVEL_Z", "1.65")
)

APPROVAL_THRESHOLD_INR: int = int(
    os.getenv("APPROVAL_THRESHOLD_INR", "50000")
)

# Scheduling configuration
TIMEZONE: str = os.getenv("TIMEZONE", "Asia/Kolkata")


# Display settings when this module is executed directly
if __name__ == "__main__":
    print("Demand Forecasting & Replenishment")
    print("----------------------------------")
    print("Forecast horizon:", FORECAST_HORIZON_WEEKS, "weeks")
    print("Service level Z:", SERVICE_LEVEL_Z)
    print("Approval threshold: INR", APPROVAL_THRESHOLD_INR)
    print("Minimum history:", MIN_HISTORY_WEEKS, "weeks")
    print("Timezone:", TIMEZONE)
    print("----------------------------------")
    print("Configuration loaded successfully.")
