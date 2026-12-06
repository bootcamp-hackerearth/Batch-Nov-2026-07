"""app/ingest/reference.py and the sample data generator (scripts/make_sample.py)."""
from datetime import date

import pytest

from app.ingest import reference


def test_load_skus(sample_dir):
    skus = reference.load_skus(sample_dir / "sku_master.csv")
    assert len(skus) == 10 and skus[0].sku_id == "SKU001" and skus[0].case_pack == 6


def test_load_promotions_blank_means_all(sample_dir):
    promos = reference.load_promotions(sample_dir / "promotions_sample.csv")
    assert len(promos) == 68 and all(p.store_id is None and p.sku_id for p in promos)


def test_load_holidays(sample_dir):
    holidays = reference.load_holidays(sample_dir / "holidays_sample.csv")
    assert date(2026, 1, 26) in holidays and len(holidays) == 7


def test_load_inventory(sample_dir):
    stock = reference.load_inventory(sample_dir / "inventory_sample.csv")
    assert stock[("SKU001", "ST01")] == (20, 10) and len(stock) == 26


def test_sample_generator_is_deterministic(tmp_path, monkeypatch):
    from scripts import make_sample
    monkeypatch.setattr(make_sample, "OUT", tmp_path)
    make_sample.main()
    assert len((tmp_path / "sales_sample.csv").read_text().splitlines()) == 10269       # header + rows
    assert len((tmp_path / "promotions_sample.csv").read_text().splitlines()) == 69
    assert (tmp_path / "returns_sample.csv").read_text().count("-") >= 3
    first = (tmp_path / "sales_sample.csv").read_bytes()
    make_sample.main()
    assert (tmp_path / "sales_sample.csv").read_bytes() == first                         # seed 42


@pytest.mark.parametrize("name", ["sales_sample.csv", "returns_sample.csv", "sku_master.csv",
                                  "promotions_sample.csv", "holidays_sample.csv", "inventory_sample.csv"])
def test_sample_files_exist(sample_dir, name):
    assert (sample_dir / name).exists()
