from app.ingest.importer import import_sales, aggregate_weekly


def test_negative_units_rejected(tmp_path):

    file_path = tmp_path / "sales.csv"

    file_path.write_text(
        "sku_id,store_id,sale_date,units,net_sales\n"
        "SKU001,STR001,2026-11-23,20,6000.00\n"
        "SKU001,STR001,2026-11-24,-3,-900.00\n",
        encoding="utf-8"
    )

    sales, rejected = import_sales(file_path)

    assert len(sales) == 1
    assert len(rejected) == 1
    assert rejected[0]["reason"] == "negative units"

    weekly = aggregate_weekly(sales)

    assert len(weekly) == 1
    assert weekly[0].units == 20