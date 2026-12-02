
# Calculates the percentage error between actual and forecast sales
def calculate_wape(
    actuals: list[float],
    forecasts: list[float]
) -> float | None:

    if len(actuals) != len(forecasts):
        raise ValueError("Actual and forecast lengths must match")

    total_actual = sum(actuals)

    # WAPE cannot be calculated when total actual sales is zero
    if total_actual == 0:
        return None

    total_error = 0.0

    for actual, forecast in zip(actuals, forecasts):
        total_error += abs(actual - forecast)

    wape = (total_error / total_actual) * 100

    return wape


if __name__ == "__main__":

    actuals = [10, 12]
    forecasts = [9, 15]

    print("=" * 45)
    print("FORECAST ACCURACY - WAPE")
    print("=" * 45)

    print("Actual sales:", actuals)
    print("Forecast sales:", forecasts)

    result = calculate_wape(actuals, forecasts)

    if result is None:
        print("WAPE is undefined")
    else:
        print(f"WAPE: {result:.1f}%")
