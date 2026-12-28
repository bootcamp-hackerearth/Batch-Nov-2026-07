
import pytest

from app.accuracy.wape import calculate_wape


@pytest.mark.parametrize(
    "baseline, model, expected",
    [
        ([80, 80], [95, 95], True),
        ([95, 95], [80, 80], False),
        ([90, 90], [90, 90], False)
    ]
)
def test_model_selection(baseline, model, expected):

    actual = [100, 100]

    baseline_wape = calculate_wape(actual, baseline)
    model_wape = calculate_wape(actual, model)

    accepted = model_wape < baseline_wape

    assert accepted == expected
