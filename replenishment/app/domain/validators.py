from datetime import date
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

#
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