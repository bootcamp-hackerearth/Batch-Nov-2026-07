import pytest

from accuracy import calculate_mae


@pytest.mark.parametrize(
    "actual, predicted, expected",
    [
        ([10, 14, 15], [11.25, 11.25, 11.25], 7.75 / 3),
        ([10, 12, 14], [10, 12, 14], 0.0),
        ([10, 20], [15, 15], 5.0)
    ]
)
def test_calculate_mae(actual, predicted, expected):

    assert calculate_mae(
        actual, predicted
    ) == pytest.approx(expected)


def test_empty_values():

    with pytest.raises(ValueError):
        calculate_mae([], [])


def test_different_lengths():

    with pytest.raises(ValueError):
        calculate_mae([10, 12], [11])