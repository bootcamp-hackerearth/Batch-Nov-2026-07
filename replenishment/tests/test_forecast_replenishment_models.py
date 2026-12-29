"""Tests for the forecast and replenishment recommendation models."""
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.db import Forecast, Inventory, ReplenishmentRec, Sku, Store, database

def add_master_data(session):
    session.add_all([
        Sku(
            sku_id="SKU001",
            category="Beverages",
            case_pack=6,
            moq=0,
            lead_time_days=5,
            unit_cost=Decimal("45.50"),
        ),
        Store(store_id="STORE001", format="standard", region="South"),
    ])
    session.commit()


def test_forecast_table_definition():
    table = database.Model.metadata.tables["forecast"]
    assert list(table.columns.keys()) == [
        "run_id", "sku_id", "store_id", "week_start",
        "model", "units", "provisional", "is_holdout",
    ]
    assert [column.name for column in table.primary_key.columns] == [
        "run_id", "sku_id", "store_id", "week_start", "model",
    ]
    assert {fk.target_fullname for fk in table.foreign_keys} == {
        "sku.sku_id", "store.store_id",
    }


def test_replenishment_rec_table_definition():
    table = database.Model.metadata.tables["replenishment_rec"]
    assert list(table.columns.keys()) == [
        "rec_id", "sku_id", "store_id", "created_at", "reorder_point",
        "safety_stock", "order_qty", "order_value", "status", "drivers",
    ]
    assert [column.name for column in table.primary_key.columns] == ["rec_id"]
    assert {fk.target_fullname for fk in table.foreign_keys} == {
        "sku.sku_id", "store.store_id",
    }


def test_forecast_round_trip(sqlite_session):
    add_master_data(sqlite_session)
    row = Forecast(
        sku_id="SKU001",
        store_id="STORE001",
        week_start=date(2026, 12, 21),
        model="baseline",
        units=Decimal("120.50"),
    )
    sqlite_session.add(row)
    sqlite_session.commit()

    result = sqlite_session.get(
        Forecast,
        (row.run_id, "SKU001", "STORE001", date(2026, 12, 21), "baseline"),
    )
    assert result is not None
    assert len(row.run_id) == 36
    assert result.units == Decimal("120.50")
    assert result.provisional is False


def test_forecast_accepts_lightgbm_model(sqlite_session):
    add_master_data(sqlite_session)
    sqlite_session.add(Forecast(
        sku_id="SKU001",
        store_id="STORE001",
        week_start=date(2026, 12, 21),
        model="lgbm_beverages",
        units=Decimal("85.00"),
        provisional=True,
    ))
    sqlite_session.commit()


def test_forecast_can_store_baseline_and_model_for_same_week(sqlite_session):
    add_master_data(sqlite_session)
    shared_run_id = "11111111-1111-4111-8111-111111111111"
    sqlite_session.add_all([
        Forecast(
            run_id=shared_run_id,
            sku_id="SKU001",
            store_id="STORE001",
            week_start=date(2026, 12, 21),
            model="baseline",
            units=Decimal("100.00"),
        ),
        Forecast(
            run_id=shared_run_id,
            sku_id="SKU001",
            store_id="STORE001",
            week_start=date(2026, 12, 21),
            model="lgbm_beverages",
            units=Decimal("105.00"),
        ),
    ])
    sqlite_session.commit()


def test_forecast_rejects_unknown_model(sqlite_session):
    add_master_data(sqlite_session)
    sqlite_session.add(Forecast(
        sku_id="SKU001",
        store_id="STORE001",
        week_start=date(2026, 12, 21),
        model="random_forest",
        units=Decimal("85.00"),
    ))
    with pytest.raises(IntegrityError):
        sqlite_session.commit()


def test_replenishment_rec_round_trip(sqlite_session):
    add_master_data(sqlite_session)
    row = ReplenishmentRec(
        sku_id="SKU001",
        store_id="STORE001",
        reorder_point=Decimal("30.00"),
        safety_stock=Decimal("14.76"),
        order_qty=24,
        order_value=Decimal("1092.00"),
        status="auto_approved",
        drivers=["high demand", "low stock"],
    )
    sqlite_session.add(row)
    sqlite_session.commit()

    result = sqlite_session.get(ReplenishmentRec, row.rec_id)
    assert result is not None
    assert len(row.rec_id) == 36
    assert result.status == "auto_approved"
    assert result.drivers == ["high demand", "low stock"]
    assert result.created_at is not None


@pytest.mark.parametrize("status", ["pending", "approved", "rejected", "auto_approved"])
def test_replenishment_rec_accepts_allowed_statuses(sqlite_session, status):
    add_master_data(sqlite_session)
    sqlite_session.add(ReplenishmentRec(
        sku_id="SKU001",
        store_id="STORE001",
        reorder_point=Decimal("30.00"),
        safety_stock=Decimal("14.76"),
        order_qty=24,
        order_value=Decimal("1092.00"),
        status=status,
        drivers=[],
    ))
    sqlite_session.commit()


def test_replenishment_rec_rejects_unknown_status(sqlite_session):
    add_master_data(sqlite_session)
    sqlite_session.add(ReplenishmentRec(
        sku_id="SKU001",
        store_id="STORE001",
        reorder_point=Decimal("30.00"),
        safety_stock=Decimal("14.76"),
        order_qty=24,
        order_value=Decimal("1092.00"),
        status="new",
        drivers=[],
    ))
    with pytest.raises(IntegrityError):
        sqlite_session.commit()


def test_replenishment_rec_rejects_negative_order_qty(sqlite_session):
    add_master_data(sqlite_session)
    sqlite_session.add(ReplenishmentRec(
        sku_id="SKU001",
        store_id="STORE001",
        reorder_point=Decimal("30.00"),
        safety_stock=Decimal("14.76"),
        order_qty=-1,
        order_value=Decimal("1092.00"),
        status="pending",
        drivers=[],
    ))
    with pytest.raises(IntegrityError):
        sqlite_session.commit()

def test_inventory_table_definition():
    table = database.Model.metadata.tables["inventory"]

    assert list(table.columns.keys()) == [
        "sku_id", "store_id", "on_hand", "on_order",
    ]

    assert [column.name for column in table.primary_key.columns] == [
        "sku_id", "store_id",
    ]

    assert {fk.target_fullname for fk in table.foreign_keys} == {
        "sku.sku_id", "store.store_id",
    }


def test_inventory_round_trip(sqlite_session):
    add_master_data(sqlite_session)

    row = Inventory(
        sku_id="SKU001",
        store_id="STORE001",
        on_hand=20,
        on_order=10,
    )

    sqlite_session.add(row)
    sqlite_session.commit()

    result = sqlite_session.get(
        Inventory,
        ("SKU001", "STORE001"),
    )

    assert result is not None
    assert result.on_hand == 20
    assert result.on_order == 10


def test_inventory_rejects_negative_stock(sqlite_session):
    add_master_data(sqlite_session)

    sqlite_session.add(Inventory(
        sku_id="SKU001",
        store_id="STORE001",
        on_hand=-5,
        on_order=10,
    ))

    with pytest.raises(IntegrityError):
        sqlite_session.commit()


def test_all_models_are_registered():
    assert set(database.Model.metadata.tables) == {
        "promotion", "holiday", "sales_return", "app_user",
        "sku",
        "store",
        "sales_weekly",
        "forecast",
        "replenishment_rec",
        "approval",
        "forecast_run",
        "inventory",
        "sales_daily",
    }
