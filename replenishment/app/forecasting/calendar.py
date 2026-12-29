from datetime import timedelta


def promotion_flag(week_start, periods):
    """F-02: at least three distinct covered days, inclusive of endpoints."""
    week_end = week_start + timedelta(days=6)
    covered = set()
    for start, end in periods:
        day = max(week_start, start)
        until = min(week_end, end)
        while day <= until:
            covered.add(day)
            if len(covered) >= 3:
                return 1
            day += timedelta(days=1)
    return 0
