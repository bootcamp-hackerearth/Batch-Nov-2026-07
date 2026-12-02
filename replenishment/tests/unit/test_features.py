
from datetime import date, timedelta

from app.features.features import FeatureBuilder


# Create small sample files to verify feature calculations
def test_build_features(tmp_path):

    sales_file = tmp_path / "sales.csv"
    promotion_file = tmp_path / "promotions.csv"
    holiday_file = tmp_path / "holidays.csv"

    sales_data = [
        "sku_id,store_id,week_start,units"
    ]

    start_date = date(2025, 1, 6)

    for week in range(53):

        week_start = start_date + timedelta(weeks=week)

        sales_data.append(
            f"SKU001,STR001,{week_start},{100 + week}"
        )

    sales_file.write_text(
        "\n".join(sales_data),
        encoding="utf-8"
    )

    promotion_file.write_text(
        "sku_id,store_id,start_date,end_date\n"
        "SKU001,STR001,2026-01-05,2026-01-07\n",
        encoding="utf-8"
    )

    holiday_file.write_text(
        "holiday_date,name\n"
        "2026-01-06,Test Holiday\n",
        encoding="utf-8"
    )

    builder = FeatureBuilder(
        sales_file,
        promotion_file,
        holiday_file
    )

    features = builder.build_features()

    first = features[0]
    last = features[-1]

    assert len(features) == 53

    assert first["lag_1w"] == 0
    assert first["lag_4w"] == 0
    assert first["lag_52w"] == 0

    assert last["lag_1w"] == 151
    assert last["lag_4w"] == 148
    assert last["lag_52w"] == 100

    assert last["rolling_mean_4w"] == 149.5
    assert last["week_of_year"] == 2
    assert last["promo_flag"] == 1
    assert last["holiday_flag"] == 1

    # A two-day promotion should not set the flag
    builder.promotions[0]["end_date"] = "2026-01-06"

    assert builder.get_promo_flag(
        "SKU001", "STR001", date(2026, 1, 5)
    ) == 0
