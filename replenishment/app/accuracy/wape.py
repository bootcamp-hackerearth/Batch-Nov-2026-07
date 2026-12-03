#Accuracy (F-05): WAPE on the holdout (TDD section 15)."""

from typing import Optional, Sequence

#WAPE = sum(abs(actual - forecast)) / sum(actual) x 100.
def wape(actuals: Sequence[float], forecasts: Sequence[float], digits: Optional[int] = 1) -> Optional[float]:
    """WAPE as a percentage, or None when it is undefined.

    WAPE = sum(abs(actual - forecast)) / sum(actual) x 100, rounded to `digits`
    decimals (default 1, as reported). digits=None returns the unrounded value,
    which is what the accept/reject decision compares.
    If the sum of actuals is 0 the result is undefined (None) and the caller
    must treat the model as rejected.
    """
    if len(actuals) != len(forecasts):
        raise ValueError("actuals and forecasts must be the same length")
    if len(actuals) == 0:
        raise ValueError("at least one actual/forecast pair is required")
    numerator = sum(abs(a - f) for a, f in zip(actuals, forecasts))
    denominator = sum(actuals)
    if denominator == 0:
        return None
    value = numerator / denominator * 100
    return value if digits is None else round(value, digits)