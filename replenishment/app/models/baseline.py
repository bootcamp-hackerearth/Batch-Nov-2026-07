def calculate_level_ratio(recent_4_weeks, previous_year_4_weeks):
    if previous_year_4_weeks == 0:
        return 1.0

    return recent_4_weeks / previous_year_4_weeks


def seasonal_naive_forecast(previous_year_units, level_ratio):
    return previous_year_units * level_ratio