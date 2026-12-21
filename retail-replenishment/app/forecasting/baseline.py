def moving_average_forecast(weekly_units, horizon_weeks, window=8):
    if horizon_weeks <= 0:
        raise ValueError("horizon_weeks must be positive")
    if not weekly_units:
        raise ValueError("weekly_units cannot be empty")
    if any(value < 0 for value in weekly_units):
        raise ValueError("weekly units cannot be negative")
    history = weekly_units[-window:]
    average = sum(history) / len(history)
    return [round(average, 2) for _ in range(horizon_weeks)]
