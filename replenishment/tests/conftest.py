"""Shared fixtures. Sample data comes from scripts/make_sample.py (seed 42) plus inventory_sample.csv."""
from pathlib import Path

import pytest

from app.accuracy.report import build_report
from app.ingest.importer import import_sales
from app.ingest.reference import load_holidays, load_inventory, load_promotions, load_skus
from app.models.runner import run_forecast_all

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "sample"


@pytest.fixture(scope="session")
def sample_dir() -> Path:
    if not (SAMPLE / "sales_sample.csv").exists():
        from scripts import make_sample
        make_sample.main()                                   # regenerates the seed-42 files
    if not (SAMPLE / "inventory_sample.csv").exists():
        pytest.fail("data/sample/inventory_sample.csv is missing (it is committed, not generated)")
    return SAMPLE


@pytest.fixture(scope="session")
def sales_import(sample_dir):
    return import_sales(sample_dir / "sales_sample.csv")


@pytest.fixture(scope="session")
def weekly_units(sales_import):
    return {key: totals[0] for key, totals in sales_import.weekly.items()}


@pytest.fixture(scope="session")
def skus(sample_dir):
    return {s.sku_id: s for s in load_skus(sample_dir / "sku_master.csv")}


@pytest.fixture(scope="session")
def sku_category(skus):
    return {sku_id: s.category for sku_id, s in skus.items()}


@pytest.fixture(scope="session")
def promotions(sample_dir):
    return load_promotions(sample_dir / "promotions_sample.csv")


@pytest.fixture(scope="session")
def holidays(sample_dir):
    return load_holidays(sample_dir / "holidays_sample.csv")


@pytest.fixture(scope="session")
def inventory(sample_dir):
    return load_inventory(sample_dir / "inventory_sample.csv")


@pytest.fixture(scope="session")
def accuracy_report(weekly_units, sku_category, promotions, holidays):
    return build_report(weekly_units, sku_category, promotions, holidays)


@pytest.fixture(scope="session")
def accepted(accuracy_report):
    return {category: r["accepted"] for category, r in accuracy_report.items()}


@pytest.fixture(scope="session")
def baseline_only(sku_category):
    return {category: False for category in set(sku_category.values())}


@pytest.fixture(scope="session")
def forecasts(weekly_units, sku_category, promotions, holidays, accepted):
    return run_forecast_all(weekly_units, sku_category, promotions, holidays, accepted)
