def calculate_wape(actual_values, forecast_values):

    if len(actual_values) != len(forecast_values):
        raise ValueError("Actual and forecast lengths must match")

    if not actual_values:
        return None

    total_actual = sum(actual_values)

    if total_actual == 0:
        return None

    total_error = 0

    for actual, forecast in zip(actual_values, forecast_values):
        total_error += abs(actual - forecast)

    wape = (total_error / total_actual) * 100

    return round(wape, 2)
