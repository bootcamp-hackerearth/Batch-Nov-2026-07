from typing import Optional, Sequence

#WAPE = sum(abs(actual - forecast)) / sum(actual) x 100.
def wape(actuals: Sequence[float], forecasts: Sequence[float]) -> Optional[float]:
    if len(actuals) != len(forecasts):
        raise ValueError("actuals and forecasts must be the same length")
    
    if len(actuals) == 0:
        raise ValueError("at least one actual/forecast pair is required")
    
    numerator = sum(abs(a - f) for a, f in zip(actuals, forecasts))
    denominator = sum(actuals)

    if denominator == 0:
        return None
    
    return round(numerator / denominator * 100, 1)