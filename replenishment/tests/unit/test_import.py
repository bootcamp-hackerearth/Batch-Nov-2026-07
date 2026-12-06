"""F-01: the sales importer (BRD T-01, R-05)."""
import io
from datetime import date
from decimal import Decimal

import pytest

from app.ingest import importer
from app.ingest.importer import InvalidHeaderError, import_sales, week_start_of

HEADER = "sku_id,store_id,sale_date,units,net_sales\n"
GOOD = HEADER + (
    "SKU001,ST01,2026-11-30,5,250.00\n"
    "SKU001,ST01,2026-12-01,3,150.00\n"
    "SKU001,ST01,2026-12-06,4,200.00\n"
    "SKU001,ST01,2026-12-07,6,300.00\n"
)


@pytest.mark.parametrize("day, monday", [
    (date(2026, 11, 30), date(2026, 11, 30)), (date(2026, 12, 6), date(2026, 11, 30)),
    (date(2026, 12, 7), date(2026, 12, 7)),
])
def test_week_start_of(day, monday):
    assert week_start_of(day) == monday


def test_weekly_and_daily_aggregation():
    result = import_sales(io.StringIO(GOOD))
    assert (result.rows_loaded, result.rows_rejected) == (4, 0)
    assert result.weekly[("SKU001", "ST01", date(2026, 11, 30))] == [12, Decimal("600.00")]     # Sunday joins Monday's week
    assert result.weekly[("SKU001", "ST01", date(2026, 12, 7))] == [6, Decimal("300.00")]
    assert result.daily[("SKU001", "ST01", date(2026, 12, 1))] == 3


def test_negative_units_rejected_with_reason():                      # T-01 / R-05
    text = HEADER + "SKU002,ST01,2026-12-01,-3,-90.00\nSKU002,ST01,2026-12-02,2,60.00\n"
    result = import_sales(io.StringIO(text))
    assert (result.rows_loaded, result.rows_rejected) == (1, 1)
    assert "negative units" in result.reasons[0] and result.reasons[0].startswith("row 2")
    assert ("SKU002", "ST01", date(2026, 11, 30)) in result.weekly


def test_returns_feed_accepts_negative_units():
    result = import_sales(io.StringIO(HEADER + "SKU002,ST01,2026-12-01,-3,-90.00\n"), returns_feed=True)
    assert (result.rows_loaded, result.rows_rejected) == (1, 0)
    assert result.weekly[("SKU002", "ST01", date(2026, 11, 30))][0] == -3


@pytest.mark.parametrize("row, reason", [
    (",ST01,2026-12-01,1,10", "missing sku_id"),
    ("S1,,2026-12-01,1,10", "missing store_id"),
    ("S1,ST01,not-a-date,1,10", "invalid sale_date"),
    ("S1,ST01,2026-12-01,abc,10", "invalid units"),
    ("S1,ST01,2026-12-01,2.5,10", "invalid units"),
    ("S1,ST01,2026-12-01,1,xyz", "invalid net_sales"),
    ("S1,ST01,2026-12-01,1,NaN", "invalid net_sales"),
])
def test_bad_rows_are_rejected_with_a_reason(row, reason):
    result = import_sales(io.StringIO(HEADER + row + "\n"))
    assert result.rows_loaded == 0 and result.rows_rejected == 1
    assert reason in result.reasons[0]


def test_wrong_header_raises():
    with pytest.raises(InvalidHeaderError, match="missing columns"):
        import_sales(io.StringIO("sku,store,date,qty\nA,B,2026-12-01,1\n"))
    assert issubclass(InvalidHeaderError, ValueError)


def test_empty_file_raises():
    with pytest.raises(InvalidHeaderError):
        import_sales(io.StringIO(""))


def test_response_shape_for_the_api():
    result = import_sales(io.StringIO(HEADER + "S1,ST01,2026-12-01,-1,5\n"))
    assert set(result.as_response()) == {"rows_loaded", "rows_rejected", "reasons"}


def test_reads_a_file_path_and_handles_a_bom(tmp_path):
    path = tmp_path / "sales.csv"
    path.write_text(GOOD, encoding="utf-8-sig")
    assert import_sales(path).rows_loaded == 4


def test_sample_file(sales_import):
    assert (sales_import.rows_loaded, sales_import.rows_rejected) == (10268, 0)


def test_command_line(tmp_path, capsys, monkeypatch):
    path = tmp_path / "s.csv"
    path.write_text(GOOD, encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["importer", str(path)])
    importer.main()
    out = capsys.readouterr().out
    assert "'rows_loaded': 4" in out and "SKU001 ST01 2026-11-30 units=12 net_sales=600.00" in out
