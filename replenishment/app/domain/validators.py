#input cleaner
def clean_text(value: str, field: str) -> str:
    """Trim, collapse repeated spaces, and reject empty text."""
    if not isinstance(value, str):
        raise TypeError(f"{field} must be text")
    cleaned = " ".join(value.split())
    if not cleaned:
        raise ValueError(f"{field} cannot be empty")
    return cleaned