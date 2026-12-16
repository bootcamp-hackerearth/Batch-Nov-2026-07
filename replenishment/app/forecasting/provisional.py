def is_provisional(history_weeks, minimum_weeks=8):
    if history_weeks < 0:
        raise ValueError("History weeks cannot be negative")

    return history_weeks < minimum_weeks


def calculate_provisional_demand(category_average):
    if category_average < 0:
        raise ValueError(
            "Category average cannot be negative"
        )

    return round(category_average * 0.8, 2)