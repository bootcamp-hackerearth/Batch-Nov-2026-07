def generate_recommendation_drivers(
    forecast_units_next_8w,
    daily_demand,
    safety_stock,
    reorder_point,
    on_hand,
    on_order
):
    drivers = [
        f"Forecast demand for next 8 weeks: {forecast_units_next_8w:.0f} units",
        f"Safety stock required: {safety_stock:.2f} units",
        f"Available stock: {on_hand + on_order} units"
    ]

    return drivers