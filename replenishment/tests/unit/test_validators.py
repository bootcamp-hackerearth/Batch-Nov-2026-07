"""app/domain/validators.py"""
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.domain.validators import clean_text, to_decimal_2, to_utc_datetime, to_uuid, to_week_start


@pytest.mark.parametrize("raw, expected", [("  SKU001 ", "SKU001"), ("a   b", "a b"), ("x", "x")])
def test_clean_text_trims_and_collapses(raw, expected):
    assert clean_text(raw, "f") == expected


@pytest.mark.parametrize("raw", ["", "   "])
def test_clean_text_rejects_empty(raw):
    with pytest.raises(ValueError, match="f cannot be empty"):
        clean_text(raw, "f")


def test_clean_text_rejects_non_text():
    with pytest.raises(TypeError):
        clean_text(5, "f")                                                   # type: ignore[arg-type]


def test_to_week_start_accepts_monday_as_date_or_text():
    assert to_week_start("2026-11-30", "w") == date(2026, 11, 30)
    assert to_week_start(date(2026, 11, 30), "w") == date(2026, 11, 30)


def test_to_week_start_rejects_other_days_and_types():
    with pytest.raises(ValueError, match="Monday"):
        to_week_start("2026-12-01", "w")
    with pytest.raises(TypeError):
        to_week_start(5, "w")


@pytest.mark.parametrize("raw, expected", [(31.256, "31.26"), ("1250.5", "1250.50"), (3, "3.00")])
def test_to_decimal_2(raw, expected):
    assert to_decimal_2(raw, "x") == Decimal(expected)


def test_to_uuid():
    value = uuid.uuid4()
    assert to_uuid(value, "id") is value
    assert to_uuid(str(value), "id") == value
    with pytest.raises(ValueError, match="valid UUID"):
        to_uuid("nope", "id")
    with pytest.raises(TypeError):
        to_uuid(5, "id")


def test_to_utc_datetime():
    assert to_utc_datetime("2026-12-02T06:00:00", "t") == datetime(2026, 12, 2, 6, tzinfo=timezone.utc)
    ist = timezone(timedelta(hours=5, minutes=30))
    assert to_utc_datetime(datetime(2026, 12, 2, 11, 30, tzinfo=ist), "t").hour == 6
    with pytest.raises(TypeError):
        to_utc_datetime(5, "t")
