def generate_recommendation_drivers(
    forecast_units_next_8w,
    daily_demand,
    safety_stock,
    reorder_point,
    on_hand,
    on_order
):
    stock_position = on_hand + on_order

    return [
        (
            f"Expected demand is "
            f"{forecast_units_next_8w:.2f} units "
            f"over the next 8 weeks "
            f"({daily_demand:.2f} units per day)"
        ),
        (
            f"Safety stock of {safety_stock:.2f} units "
            f"is required to handle demand variability"
        ),
        (
            f"Stock position of {stock_position} units "
            f"is below the reorder point of "
            f"{reorder_point:.2f} units"
        )
    ]