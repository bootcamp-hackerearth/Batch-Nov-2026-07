import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

#input cleaner
def clean_text(value: str, field: str) -> str:
    """Trim, collapse repeated spaces, and reject empty text."""
    if not isinstance(value, str):
        raise TypeError(f"{field} must be text")
    cleaned = " ".join(value.split())
    if not cleaned:
        raise ValueError(f"{field} cannot be empty")
    return cleaned

#Check if date is monday and return
def to_week_start(value, field: str) -> date:
    if isinstance(value, str):
        value = date.fromisoformat(value)
    if not isinstance(value, date):
        raise TypeError(f"{field} must be a date")
    if value.weekday() != 0:
        raise ValueError(f"{field} must be a Monday (start of the ISO week)")
    return value

#Convert to decimal to 2 places
def to_decimal_2(value, field: str) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))

#Accept UUID or UUID string
def to_uuid(value, field: str) -> uuid.UUID:
    if isinstance(value, uuid.UUID):
        return value
    if isinstance(value, str):
        try:
            return uuid.UUID(value)
        except ValueError:
            raise ValueError(f"{field} must be a valid UUID") from None
    raise TypeError(f"{field} must be a UUID")

#Accept a datetime or ISO string
def to_utc_datetime(value, field: str) -> datetime:
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime):
        raise TypeError(f"{field} must be a datetime")
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)  # naive values are taken as UTC
    return value.astimezone(timezone.utc)