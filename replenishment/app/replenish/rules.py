import math

def calculate_daily_demand(forecast_units_next_8w):
    daily_demand = forecast_units_next_8w / 56
    return daily_demand

def calculate_safety_stock(sigma_daily, lead_time_days):
    safety_stock = 1.65 * sigma_daily * math.sqrt(lead_time_days)
    return safety_stock

def calculate_reorder_point(daily_demand, lead_time_days, safety_stock):
    reorder_point = (daily_demand * lead_time_days) + safety_stock
    return reorder_point

def calculate_stock_position(on_hand, on_order):
    return on_hand + on_order

def calculate_order_quantity(forecast_units, safety_stock, stock_position,
                             moq, case_pack):

    if case_pack <= 0:
        raise ValueError("Case pack must be greater than zero")

    raw_order = forecast_units + safety_stock - stock_position

    if raw_order <= 0:
        return 0

    required_qty = max(raw_order, moq)

    order_qty = math.ceil(required_qty / case_pack) * case_pack

    return order_qty

def calculate_order_value(order_qty, unit_cost):
    return order_qty * unit_cost

def should_reorder(stock_position, reorder_point):
    return stock_position < reorder_point