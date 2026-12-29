"""F-02: weekly features for one SKU-store."""
from datetime import timedelta

WEEK = timedelta(weeks=1)


def week_of(day):
    return day - timedelta(days=day.weekday())


def promo_flag(week_start, promotions):
    """1 if promotions cover at least 3 days of the week. promotions: (start, end) pairs."""
    days = (week_start + timedelta(days=i) for i in range(7))
    return int(sum(any(s <= d <= e for s, e in promotions) for d in days) >= 3)


def holiday_flag(week_start, holidays):
    return int(any(week_start <= h < week_start + WEEK for h in holidays))


def build_features(series, promotions=(), holidays=()):
    """series: {week_start: units}. Weeks without sales inside the series count as 0."""
    if not series:
        return []
    rows, week = [], min(series)
    while week <= max(series):
        previous = [series.get(week - n * WEEK, 0) for n in range(1, 5)]
        rows.append({
            "week_start": week,
            "units": series.get(week, 0),
            "lag_1w": previous[0],
            "lag_4w": previous[3],
            "lag_52w": series.get(week - 52 * WEEK, 0),
            # previous 4 weeks only, so the target week never leaks into its feature
            "rolling_mean_4w": sum(previous) / 4,
            "week_of_year": week.isocalendar()[1],
            "promo_flag": promo_flag(week, promotions),
            "holiday_flag": holiday_flag(week, holidays),
        })
        week += WEEK
    return rows
