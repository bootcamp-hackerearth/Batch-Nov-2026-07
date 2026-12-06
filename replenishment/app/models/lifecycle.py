"""Product lifecycle: which SKU-stores have stopped selling (R-08)."""
from datetime import date, timedelta
from typing import Mapping, Set, Tuple

DISCONTINUED_AFTER_WEEKS = 8      # R-08: no forecast row for the last 8 weeks


def discontinued_series(weekly_units: Mapping[Tuple[str, str, date], float],
                        window_weeks: int = DISCONTINUED_AFTER_WEEKS) -> Set[Tuple[str, str]]:
    """SKU-stores with no sales at all in the last `window_weeks` weeks of data.

    They are given no forecast, so (R-08) they get no recommendation either.
    """
    if not weekly_units:
        return set()
    last_week = max(w for (_s, _st, w) in weekly_units)
    cutoff = last_week - timedelta(weeks=window_weeks - 1)
    all_series = {(s, st) for (s, st, _w) in weekly_units}
    active = {(s, st) for (s, st, w), units in weekly_units.items() if w >= cutoff and units > 0}
    return all_series - active
