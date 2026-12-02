from datetime import date, timedelta


# Predicts demand using sales from the previous year
def seasonal_naive_baseline(
    history: dict[date, float],
    target_week: date
) -> float:

    previous_year_week = target_week - timedelta(weeks=52)

    if previous_year_week not in history:
        raise ValueError("Previous year sales history is missing")

    previous_year_units = history[previous_year_week]

    recent_weeks = [
        target_week - timedelta(weeks=i)
        for i in range(1, 5)
    ]

    previous_year_weeks = [
        week - timedelta(weeks=52)
        for week in recent_weeks
    ]

    level_ratio = 1.0

    # Calculate the ratio only when all required weeks exist
    if all(week in history for week in recent_weeks + previous_year_weeks):

        recent_total = sum(history[week] for week in recent_weeks)

        previous_total = sum(
            history[week] for week in previous_year_weeks
        )

        if previous_total > 0:
            level_ratio = recent_total / previous_total

    forecast = previous_year_units * level_ratio

    return forecast


if __name__ == "__main__":

    target_week = date(2026, 11, 30)

    history = {
        target_week - timedelta(weeks=1): 130,
        target_week - timedelta(weeks=2): 120,
        target_week - timedelta(weeks=3): 110,
        target_week - timedelta(weeks=4): 100,

        target_week - timedelta(weeks=52): 120,

        target_week - timedelta(weeks=53): 110,
        target_week - timedelta(weeks=54): 100,
        target_week - timedelta(weeks=55): 90,
        target_week - timedelta(weeks=56): 80
    }

    forecast = seasonal_naive_baseline(history, target_week)

    print("=" * 45)
    print("SEASONAL NAIVE BASELINE")
    print("=" * 45)

    print("SKU ID: SKU001")
    print("Store ID: STR001")
    print("Forecast week:", target_week)
    print(f"Predicted demand: {forecast:.2f} units")
