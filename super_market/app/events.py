def get_seasonal_event(date):
    month = int(date.split("-")[1])

    events = {
        1: "New Year",
        4: "Tamil New Year",
        8: "Independence Day",
        10: "Diwali Season",
        12: "Christmas"
    }

    return events.get(month, "Regular Season")


def adjust_demand_for_event(normal_demand, event):
    if event == "Diwali Season":
        return round(normal_demand * 1.5)

    elif event == "Christmas":
        return round(normal_demand * 1.3)

    return normal_demand