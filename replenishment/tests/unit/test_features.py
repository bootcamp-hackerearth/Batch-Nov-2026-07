
import pandas as pd

from replenishment.app.features.features import add_lag_1w


def test_add_lag_1w():
    data = pd.DataFrame({
        "sku_id": ["PR001", "PR001", "PR001"],
        "store_id": ["ST001", "ST001", "ST001"],
        "week_start": pd.to_datetime([
            "2026-11-02",
            "2026-11-09",
            "2026-11-16"
        ]),
        "units": [10, 15, 20]
    })

    result = add_lag_1w(data)

    assert result["lag_1w"].tolist() == [0, 10, 15]


def test_add_lag_4w():
    from replenishment.app.features.features import add_lag_4w

    data = pd.DataFrame({
        "sku_id": ["PR001"] * 5,
        "store_id": ["ST001"] * 5,
        "week_start": pd.date_range(
            start="2026-11-02",
            periods=5,
            freq="W-MON"
        ),
        "units": [10, 15, 20, 25, 30]
    })

    result = add_lag_4w(data)

    assert result["lag_4w"].tolist() == [0, 0, 0, 0, 10]



def test_add_lag_52w():
    from replenishment.app.features.features import add_lag_52w

    data = pd.DataFrame({
        "sku_id": ["PR001"] * 53,
        "store_id": ["ST001"] * 53,
        "week_start": pd.date_range(
            start="2025-11-03",
            periods=53,
            freq="W-MON"
        ),
        "units": list(range(1, 54))
    })

    result = add_lag_52w(data)

    assert result["lag_52w"].iloc[0] == 0
    assert result["lag_52w"].iloc[52] == 1



def test_add_rolling_mean_4w():
    from replenishment.app.features.features import add_rolling_mean_4w

    data = pd.DataFrame({
        "sku_id": ["PR001"] * 5,
        "store_id": ["ST001"] * 5,
        "week_start": pd.date_range(
            start="2026-11-02",
            periods=5,
            freq="W-MON"
        ),
        "units": [10, 20, 30, 40, 50]
    })

    result = add_rolling_mean_4w(data)

    expected = [0, 10, 15, 20, 25]

    assert result["rolling_mean_4w"].tolist() == expected
