"""F-03: seasonal naive baseline."""
from app.features.features import WEEK


def baseline_forecast(series, origin, horizon):
    """Forecast `horizon` weeks after `origin`, the last week treated as known."""
    first = min(series)
    recent = [origin - n * WEEK for n in range(4)]
    year_ago = [w - 52 * WEEK for w in recent]
    ratio = 1.0
    if min(year_ago) >= first:
        earlier = sum(series.get(w, 0) for w in year_ago)
        if earlier:
            ratio = sum(series.get(w, 0) for w in recent) / earlier

    result = {}
    for step in range(1, horizon + 1):
        target = origin + step * WEEK
        same_week = target - 52 * WEEK
        if first <= same_week <= origin:
            units = series.get(same_week, 0) * ratio
        else:  # under a year of history: average of the last 4 weeks
            units = sum(series.get(w, 0) for w in recent) / 4
        result[target] = round(units, 2)
    return result
