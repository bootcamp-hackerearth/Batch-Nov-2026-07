"""The sku table (TDD section 13): the SQLAlchemy model, and the same rules on a real MySQL."""
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import Numeric, String, inspect, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.extensions import database
from app.db import Sku
from app.db.connection import get_database_url
from app.db.create_tables import create_tables

SQL_FILE = Path(__file__).resolve().parents[1] / "sql" / "01_sku.sql"


def make(**changes):
    values = dict(sku_id="SKU001", category="Beverages", case_pack=6, moq=12, lead_time_days=5,
                  unit_cost=Decimal("45.50"))
    values.update(changes)
    return Sku(**values)


# ------------------------------------------------------------------ the model itself
def test_table_definition():
    table = database.Model.metadata.tables["sku"]
    assert list(table.columns.keys()) == ["sku_id", "category", "case_pack", "moq", "lead_time_days", "unit_cost"]
    assert [c.name for c in table.primary_key.columns] == ["sku_id"]
    assert {c.name: c.nullable for c in table.columns} == {
        "sku_id": False, "category": False, "case_pack": False, "moq": False,
        "lead_time_days": False, "unit_cost": False}
    assert isinstance(table.c.sku_id.type, String) and table.c.sku_id.type.length == 50
    assert isinstance(table.c.unit_cost.type, Numeric)
    assert (table.c.unit_cost.type.precision, table.c.unit_cost.type.scale) == (12, 2)


def test_constraint_names_follow_the_naming_convention():
    names = {c.name for c in database.Model.metadata.tables["sku"].constraints}
    assert names == {"pk_sku", "ck_sku_case_pack", "ck_sku_moq", "ck_sku_lead_time", "ck_sku_unit_cost"}


def test_repr_is_readable():
    assert repr(make()) == "Sku('SKU001', 'Beverages', case_pack=6, lead_time_days=5)"


def test_valid_row_round_trip(sqlite_session):
    sqlite_session.add(make())
    sqlite_session.commit()
    row = sqlite_session.get(Sku, "SKU001")
    assert row is not None and row.category == "Beverages" and row.case_pack == 6


def test_moq_defaults_to_zero(sqlite_session):
    sqlite_session.add(Sku(sku_id="S2", category="Dairy", case_pack=4, lead_time_days=3, unit_cost=Decimal("10")))
    sqlite_session.commit()
    assert sqlite_session.get(Sku, "S2").moq == 0


@pytest.mark.parametrize("changes", [
    dict(case_pack=1), dict(moq=0), dict(lead_time_days=1), dict(lead_time_days=60), dict(unit_cost=Decimal("0"))])
def test_boundary_values_are_accepted(sqlite_session, changes):
    sqlite_session.add(make(**changes))
    sqlite_session.commit()


@pytest.mark.parametrize("changes", [
    dict(case_pack=0), dict(case_pack=-6), dict(moq=-1), dict(lead_time_days=0), dict(lead_time_days=61),
    dict(unit_cost=Decimal("-0.01")), dict(category=None), dict(case_pack=None), dict(lead_time_days=None),
    dict(unit_cost=None), dict(sku_id=None),
])
def test_bad_values_are_rejected(sqlite_session, changes):
    sqlite_session.add(make(**changes))
    with pytest.raises(IntegrityError):
        sqlite_session.commit()


def test_duplicate_sku_id_is_rejected(sqlite_session):
    sqlite_session.add(make())
    sqlite_session.commit()
    sqlite_session.add(make(category="Other"))
    with pytest.raises(IntegrityError):
        sqlite_session.commit()


# ------------------------------------------------------------------ connection settings
def test_missing_database_url_gives_a_helpful_error(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match=r"Copy \.env\.example to \.env"):
        get_database_url()


def test_database_url_is_read_from_the_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "mysql+pymysql://u:p@127.0.0.1:3306/db")
    assert get_database_url() == "mysql+pymysql://u:p@127.0.0.1:3306/db"


# ------------------------------------------------------------------ on a real MySQL
def run_sql_file(engine):
    statements = "\n".join(line for line in SQL_FILE.read_text(encoding="utf-8").splitlines()
                           if not line.strip().startswith("--"))
    with engine.begin() as conn:
        for statement in filter(None, (s.strip() for s in statements.split(";"))):
            conn.exec_driver_sql(statement)


def describe(engine):
    insp = inspect(engine)
    columns = {c["name"]: (str(c["type"]).replace("NUMERIC", "DECIMAL").replace(", ", ","), c["nullable"])
               for c in insp.get_columns("sku")}
    checks = {c["name"] for c in insp.get_check_constraints("sku")}
    return columns, insp.get_pk_constraint("sku")["constrained_columns"], checks


EXPECTED_COLUMNS = {
    "sku_id": ("VARCHAR(50)", False), "category": ("VARCHAR(100)", False), "case_pack": ("INTEGER", False),
    "moq": ("INTEGER", False), "lead_time_days": ("INTEGER", False), "unit_cost": ("DECIMAL(12,2)", False)}
EXPECTED_CHECKS = {"ck_sku_case_pack", "ck_sku_moq", "ck_sku_lead_time", "ck_sku_unit_cost"}


@pytest.mark.mysql
def test_sql_file_creates_the_table(mysql_clean):
    run_sql_file(mysql_clean)
    assert describe(mysql_clean) == (EXPECTED_COLUMNS, ["sku_id"], EXPECTED_CHECKS)


@pytest.mark.mysql
def test_the_model_creates_the_same_table(mysql_clean):
    assert create_tables(mysql_clean) == ["sku"]
    assert describe(mysql_clean) == (EXPECTED_COLUMNS, ["sku_id"], EXPECTED_CHECKS)
    assert create_tables(mysql_clean) == ["sku"]                       # running it again is harmless


@pytest.mark.mysql
def test_sql_file_and_model_agree(mysql_engine):
    with mysql_engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS sku"))
    run_sql_file(mysql_engine)
    from_sql = describe(mysql_engine)
    with mysql_engine.begin() as conn:
        conn.execute(text("DROP TABLE sku"))
    create_tables(mysql_engine)
    assert describe(mysql_engine) == from_sql
    with mysql_engine.begin() as conn:
        conn.execute(text("DROP TABLE sku"))


@pytest.mark.mysql
def test_mysql_round_trip_keeps_two_decimals(mysql_clean):
    create_tables(mysql_clean)
    with Session(mysql_clean) as session:
        session.add(make(unit_cost=Decimal("45.5")))
        session.commit()
    with Session(mysql_clean) as session:
        row = session.get(Sku, "SKU001")
        assert row.unit_cost == Decimal("45.50") and str(row.unit_cost) == "45.50"


@pytest.mark.mysql
@pytest.mark.parametrize("changes, code, message", [
    (dict(case_pack=0), 3819, "ck_sku_case_pack"),
    (dict(moq=-1), 3819, "ck_sku_moq"),
    (dict(lead_time_days=0), 3819, "ck_sku_lead_time"),
    (dict(lead_time_days=61), 3819, "ck_sku_lead_time"),
    (dict(unit_cost=Decimal("-1")), 3819, "ck_sku_unit_cost"),
    (dict(category=None), 1048, "category"),
])
def test_mysql_enforces_the_rules(mysql_clean, changes, code, message):
    """MySQL reports a violated CHECK as OperationalError 3819, but NOT NULL as IntegrityError 1048."""
    create_tables(mysql_clean)
    with Session(mysql_clean) as session:
        session.add(make(**changes))
        with pytest.raises((IntegrityError, OperationalError)) as caught:
            session.commit()
    assert caught.value.orig.args[0] == code and message in caught.value.orig.args[1]


@pytest.mark.mysql
def test_mysql_rejects_a_duplicate_key(mysql_clean):
    create_tables(mysql_clean)
    with Session(mysql_clean) as session:
        session.add(make())
        session.commit()
        session.add(make(category="Other"))
        with pytest.raises(IntegrityError, match="1062"):
            session.commit()
