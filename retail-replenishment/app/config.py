from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    FORECAST_HORIZON_WEEKS: int = 8
    SERVICE_LEVEL_Z: float = 1.65
    APPROVAL_THRESHOLD_INR: int = 50000
    MIN_HISTORY_WEEKS: int = 8
    TIMEZONE: str = "Asia/Kolkata"

config = Settings()