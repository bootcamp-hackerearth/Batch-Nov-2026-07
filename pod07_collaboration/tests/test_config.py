from decimal import Decimal

from replenishment_rules.config import (
    FORECAST_HORIZON_WEEKS,
    FORECAST_HORIZON_DAYS,
    SERVICE_LEVEL_Z,
    APPROVAL_THRESHOLD_INR,
)

def test_forecast_horizon():
    assert FORECAST_HORIZON_WEEKS == 8
    assert FORECAST_HORIZON_DAYS == 56

def test_service_level():
    assert SERVICE_LEVEL_Z == 1.65

def test_approval_threshold():
    assert APPROVAL_THRESHOLD_INR == Decimal("50000.00")