import math


def calculate_safety_stock(sigma_daily, lead_time_days, service_level_z=1.65):

    safety_stock = (
        service_level_z
        * sigma_daily
        * math.sqrt(lead_time_days)
    )

    return round(safety_stock, 2)