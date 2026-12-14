
from app.services.inventory import calculate_order_quantity
from app.services.inventory import get_recommendation_status
from app.services.inventory import calculate_wape
from app.services.inventory import calculate_provisional_forecast

def test_case_pack_rounding():
    result = calculate_order_quantity(
        raw_quantity=23,
        case_pack=6,
        moq=0
    )

    assert result == 24


def test_approval_threshold_boundary():
    result = get_recommendation_status(order_value=50000)

    assert result == "auto_approved"
    

def test_order_above_approval_threshold():
    result = get_recommendation_status(order_value=50001)

    assert result == "pending"


def test_wape_calculation():
    result = calculate_wape(
        actuals=[10, 12],
        forecasts=[9, 15]
    )

    assert result == 18.2


def test_new_product_provisional_forecast():
    forecast, provisional = calculate_provisional_forecast(
        category_average=100,
        history_weeks=5,
        minimum_history_weeks=8
    )

    assert forecast == 80
    assert provisional is True
