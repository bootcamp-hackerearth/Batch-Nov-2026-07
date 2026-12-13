from app.services.inventory import calculate_safety_stock


def test_safety_stock_calculation():

    result = calculate_safety_stock(
        sigma_daily=4,
        lead_time_days=5,
        service_level_z=1.65
    )

    assert result == 14.76