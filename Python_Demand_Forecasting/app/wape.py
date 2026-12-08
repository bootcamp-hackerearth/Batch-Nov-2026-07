
def calculate_wape(actuals, forecasts):
    if len(actuals) != len(forecasts):
        raise ValueError("Actuals and forecasts must have the same length.")

    denominator = sum(actuals)

    if denominator == 0:
        return None

    numerator = sum(
        abs(actual - forecast)
        for actual, forecast in zip(actuals, forecasts)
    )

    return numerator / denominator
