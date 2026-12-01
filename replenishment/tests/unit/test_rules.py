from replenishment.app.replenish.rules import (
    calculate_daily_demand,
    calculate_safety_stock,
    calculate_reorder_point,
    calculate_stock_position,
    calculate_order_quantity,
    calculate_order_value,
    should_reorder
)

def test_calculate_daily_demand():
    result = calculate_daily_demand(560)

    assert result == 10
    
def test_calculate_safety_stock():
    result = calculate_safety_stock(4, 9)

    assert round(result, 2) == 19.8
    
def test_calculate_reorder_point():
    result = calculate_reorder_point(10, 9, 19.8)

    assert round(result, 2) == 109.8
    
def test_calculate_stock_position():
    result = calculate_stock_position(80, 20)

    assert result == 100
    
def test_calculate_order_quantity():
    result = calculate_order_quantity(100, 10, 87, 0, 6)

    assert result == 24
    
def test_calculate_order_quantity_respects_moq():
    result = calculate_order_quantity(10, 0, 0, 7, 6)

    assert result == 12
    
def test_calculate_order_value():
    result = calculate_order_value(24, 50)

    assert result == 1200
    
def test_should_reorder():
    assert should_reorder(100, 109.8) is True
    assert should_reorder(120, 109.8) is False